import httpx
from app.ai.providers import Router, local_ai_mode
from app.agents.base import Context
from app.brain import Brain

QUESTION = "Pourquoi les gens aiment-ils tellement lire des romans ?"


def test_gemini_mode_is_the_default_and_staff_can_switch(client, librarian):
    assert client.get("/api/library/info").json()["local_mode"] is False
    assert client.put("/api/v2/library/info", json={"local_mode": True}).status_code in (401, 403)
    assert client.put("/api/v2/library/info", json={"local_mode": True}, headers=librarian).json()["local_mode"] is True
    assert client.get("/api/library/info").json()["local_mode"] is True
    assert client.get("/api/v2/ai/status").json()["local_mode"] is True
    assert local_ai_mode() is True
    assert client.put("/api/v2/library/info", json={"local_mode": False}, headers=librarian).json()["local_mode"] is False
    assert local_ai_mode() is False


def test_local_mode_blocks_gemini_live_and_cloud_generation(client, librarian, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("OLLAMA_MODEL", "testmodel")
    seen = []
    cloud = type("Cloud", (), {
        "name": "cloud",
        "generate": lambda self, s, p: (seen.append("cloud"), "cloud")[1],
        "healthy": lambda self: True,
        "configured": lambda self: True,
        "model": "gemini-3.8-flash",
        "live_token": lambda self: (seen.append("live_token"), {"token": "auth_tokens/abc", "model": "gemini-3.8-live"})[1],
    })()
    local = type("Local", (), {
        "name": "local",
        "generate": lambda self, s, p: "réponse locale",
        "healthy": lambda self: True,
        "configured": lambda self: True,
        "model": "testmodel",
    })()
    router = Router(local, cloud)
    monkeypatch.setattr("app.api.v2.ai_router", router)

    assert client.post("/api/v2/ai/live-token").status_code == 200
    assert seen == ["live_token"]
    seen.clear()
    assert client.put("/api/v2/library/info", json={"local_mode": True}, headers=librarian).status_code == 200
    assert client.post("/api/v2/ai/live-token").status_code == 403
    assert Brain(router).handle(QUESTION, Context(), agent="library_assistant")["provider"] == "local"
    assert seen == []


def test_stt_requires_local_engine_and_rejects_remote_host(client, monkeypatch):
    audio = {"audio": ("v.webm", b"audio-bytes", "audio/webm")}
    assert client.post("/api/v2/stt", files=audio).status_code == 503
    monkeypatch.setenv("LOCAL_STT_URL", "https://example.com/transcribe")
    assert client.post("/api/v2/stt", files=audio).status_code == 503
    assert client.get("/api/library/info").json()["local_stt"] is False


def test_stt_forwards_audio_to_local_engine(client, monkeypatch):
    monkeypatch.setenv("LOCAL_STT_URL", "http://127.0.0.1:9876/transcribe")
    seen = []

    def handler(req):
        seen.append((str(req.url), req.content, req.headers.get("content-type")))
        return httpx.Response(200, json={"text": " Bonjour "})

    fake = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr("app.api.v2.httpx.Client", lambda **kw: fake)
    r = client.post("/api/v2/stt?language=fr", files={"audio": ("v.webm", b"audio-bytes", "audio/webm")})
    assert r.status_code == 200
    assert r.json() == {"text": "Bonjour", "language": "fr", "provider": "local"}
    assert seen[0][0].startswith("http://127.0.0.1:9876/transcribe") and "language=fr" in seen[0][0]
    assert seen[0][1] == b"audio-bytes"
    assert client.get("/api/library/info").json()["local_stt"] is True


def test_visitor_voice_token_has_daily_cap(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setenv("GEMINI_DAILY_LIMIT", "2")
    from app.ai.providers import Gemini
    monkeypatch.setattr("app.api.v2.ai_router.cloud", Gemini(httpx.MockTransport(
        lambda req: httpx.Response(200, json={"name": "auth_tokens/abc"} if req.url.path.endswith("auth_tokens") else {"name": "models/x"}))))
    assert client.post("/api/v2/ai/live-token").status_code == 200
    assert client.post("/api/v2/ai/live-token").status_code == 200
    assert client.post("/api/v2/ai/live-token").status_code == 429
    assert "gemini_api_key" not in client.get("/").text
