"""Hybrid AI: Ollama (local) and Gemini (cloud) with automatic fallback.
Neither is required: library services keep working on rules + local catalogue."""
from __future__ import annotations
import time
import httpx
from .. import config


class AIUnavailable(Exception):
    pass


class Ollama:
    name = "local"

    def __init__(self, transport=None):
        self.transport = transport

    @property
    def url(self):
        return config.env("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

    @property
    def model(self):
        from ..db import SessionLocal, Setting
        with SessionLocal() as s:
            row = s.get(Setting, "ai.ollama_model")
        return row.value if row and row.value else config.env("OLLAMA_MODEL", "")

    def configured(self) -> bool:
        return bool(self.model)

    def installed_models(self) -> list[str]:
        try:
            with self._client(2) as c:
                return [m["name"] for m in c.get(f"{self.url}/api/tags").raise_for_status().json().get("models", [])]
        except (httpx.HTTPError, ValueError, KeyError):
            return []

    def _client(self, timeout):
        return httpx.Client(timeout=timeout, transport=self.transport, trust_env=False)

    def healthy(self) -> bool:
        if not self.configured():
            return False
        try:
            with self._client(2) as c:
                names = [m["name"] for m in c.get(f"{self.url}/api/tags").raise_for_status().json().get("models", [])]
            return any(n == self.model or n.split(":")[0] == self.model for n in names)
        except (httpx.HTTPError, ValueError, KeyError):
            return False

    def generate(self, system: str, prompt: str) -> str:
        if not self.configured():
            raise AIUnavailable("OLLAMA_MODEL not set")
        try:
            with self._client(config.env_int("OLLAMA_TIMEOUT", 90)) as c:
                r = c.post(f"{self.url}/api/chat", json={"model": self.model, "stream": False, "messages": [
                    {"role": "system", "content": system}, {"role": "user", "content": prompt}]})
                out = r.raise_for_status().json()["message"]["content"].strip()
        except (httpx.HTTPError, ValueError, KeyError) as e:
            raise AIUnavailable(f"ollama: {type(e).__name__}") from e
        if not out:
            raise AIUnavailable("ollama: empty answer")
        return out


class Gemini:
    name = "cloud"
    BASE = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, transport=None):
        self.transport = transport

    @property
    def key(self):
        return config.env("GEMINI_API_KEY")

    @property
    def model(self):
        return config.env("GEMINI_MODEL", "gemini-3.8-flash")

    @property
    def live_model(self):
        return config.env("GEMINI_LIVE_MODEL", "gemini-3.8-live")

    def configured(self) -> bool:
        return bool(self.key)

    def _request(self, method, path, base=None, **kw):
        if not self.key:
            raise AIUnavailable("GEMINI_API_KEY not set")
        try:
            with httpx.Client(timeout=30, transport=self.transport) as c:
                # Key goes in a header, never in the URL, so it cannot leak into logs.
                return c.request(method, f"{base or self.BASE}/{path}", headers={"x-goog-api-key": self.key}, **kw).raise_for_status().json()
        except (httpx.HTTPError, ValueError) as e:
            raise AIUnavailable(f"gemini: {type(e).__name__}") from e

    def healthy(self) -> bool:
        if not self.key:
            return False
        try:
            self._request("GET", f"models/{self.model}")
            return True
        except AIUnavailable:
            return False

    def generate(self, system: str, prompt: str, image_jpeg_b64: str | None = None) -> str:
        parts = [{"text": prompt}]
        if image_jpeg_b64:
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": image_jpeg_b64}})
        data = self._request("POST", f"models/{self.model}:generateContent", json={
            "system_instruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": parts}]})
        try:
            out = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
        except (KeyError, IndexError) as e:
            raise AIUnavailable("gemini: no candidate") from e
        if not out:
            raise AIUnavailable("gemini: empty answer")
        return out

    def live_token(self) -> dict:
        """Short-lived single-use token so the browser never receives the API key."""
        from datetime import datetime, timedelta, timezone
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        t = datetime.now(timezone.utc)
        # v1alpha: the version the @google/genai JS SDK requires for ephemeral tokens.
        data = self._request("POST", "auth_tokens", base=self.BASE.replace("v1beta", "v1alpha"), json={
            "uses": 1, "expireTime": (t + timedelta(minutes=30)).strftime(fmt),
            "newSessionExpireTime": (t + timedelta(minutes=2)).strftime(fmt)})
        if "name" not in data:
            raise AIUnavailable("gemini: no token")
        return {"token": data["name"], "model": self.live_model}


def local_ai_mode() -> bool:
    """Persistent local-only mode chosen by staff; defaults to PRIVACY_LOCAL_ONLY."""
    from ..db import SessionLocal, Setting
    with SessionLocal() as s:
        row = s.get(Setting, "ai.local_only")
    return row.value == "1" if row else config.env_bool("PRIVACY_LOCAL_ONLY")


def local_stt_url() -> str | None:
    """Only a loopback speech-to-text engine is allowed; nothing is sent to a remote host."""
    from urllib.parse import urlparse
    url = config.env("LOCAL_STT_URL").strip().rstrip("/")
    if not url:
        return None
    host = urlparse(url).hostname
    return url if host in ("127.0.0.1", "localhost", "::1") else None


class Router:
    """Order depends on the task; privacy mode never leaves the machine."""
    def __init__(self, local: Ollama | None = None, cloud: Gemini | None = None):
        self.local, self.cloud = local or Ollama(), cloud or Gemini()
        self._health, self._at = None, 0.0

    def generate(self, system: str, prompt: str, complex_task: bool = False, private: bool = False) -> tuple[str, str]:
        order = [self.cloud, self.local] if complex_task else [self.local, self.cloud]
        if private or local_ai_mode() or config.env_bool("PRIVACY_LOCAL_ONLY"):
            order = [self.local]
        errors = []
        for p in order:
            try:
                return p.generate(system, prompt), p.name
            except AIUnavailable as e:
                errors.append(str(e))
        raise AIUnavailable("; ".join(errors))

    def status(self, refresh: bool = False) -> dict:
        if refresh or self._health is None or time.monotonic() - self._at > 30:
            local, cloud = self.local.healthy(), self.cloud.healthy()
            self._health = {
                "local": {"configured": self.local.configured(), "available": local, "model": self.local.model or None,
                          "url": self.local.url, "models": self.local.installed_models()},
                "cloud": {"configured": self.cloud.configured(), "available": cloud, "model": self.cloud.model},
                "mode": "hybrid" if local and cloud else "cloud" if cloud else "local" if local else "basic",
                "privacy_local_only": config.env_bool("PRIVACY_LOCAL_ONLY"),
                "local_mode": local_ai_mode(),
                "local_stt": local_stt_url() is not None,
            }
            self._at = time.monotonic()
        return self._health


router = Router()
