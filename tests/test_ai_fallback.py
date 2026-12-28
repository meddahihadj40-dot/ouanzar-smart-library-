import json
import httpx
import pytest
from app.agents.base import Context
from app.ai.providers import AIUnavailable, Gemini, Ollama, Router
from app.brain import Brain

QUESTION = "Pourquoi les gens aiment-ils tellement lire des romans depuis des siècles ?"


def ollama(ok=True):
    def h(req):
        if not ok:
            raise httpx.ConnectError("down")
        if req.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "testmodel:latest"}]})
        return httpx.Response(200, json={"message": {"content": "réponse locale"}})
    return Ollama(httpx.MockTransport(h))


def gemini(ok=True, seen=None):
    def h(req):
        if seen is not None:
            seen.append(req)
        if not ok:
            raise httpx.ConnectError("down")
        if req.url.path.endswith("auth_tokens"):
            return httpx.Response(200, json={"name": "auth_tokens/abc"})
        if req.method == "GET":
            return httpx.Response(200, json={"name": "models/x"})
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "réponse cloud"}]}}]})
    return Gemini(httpx.MockTransport(h))


@pytest.fixture(autouse=True)
def configured(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "testmodel")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")


@pytest.mark.parametrize("local_ok,cloud_ok,expected,mode", [
    (True, True, "cloud", "hybrid"), (True, False, "local", "local"),
    (False, True, "cloud", "cloud"), (False, False, "rules", "basic")])
def test_fallback_matrix(local_ok, cloud_ok, expected, mode):
    router = Router(ollama(local_ok), gemini(cloud_ok))
    assert router.status(refresh=True)["mode"] == mode
    brain = Brain(router)
    r = brain.handle(QUESTION, Context(), agent="library_assistant")
    assert r["ok"] and r["provider"] == expected
    # basic library service works in every combination
    assert brain.handle("Je cherche un livre de sciences", Context())["data"]["books"]


def test_privacy_mode_never_calls_cloud():
    seen = []
    r = Brain(Router(ollama(False), gemini(True, seen))).handle(QUESTION, Context(private=True))
    assert seen == [] and r["provider"] == "rules"


def test_child_mode_never_calls_cloud():
    seen = []
    Brain(Router(ollama(False), gemini(True, seen))).handle(QUESTION, Context(), child_mode=True)
    assert seen == []


def test_key_is_sent_in_header_not_url():
    seen = []
    g = gemini(True, seen)
    g.generate("s", "p")
    assert g.live_token()["token"] == "auth_tokens/abc"
    assert all("test-key-not-real" not in str(r.url) for r in seen)
    assert seen[0].headers["x-goog-api-key"] == "test-key-not-real"


def test_model_cannot_route_to_staff_functions():
    class Evil:
        name = "cloud"
        def generate(self, *a): return "inventory"
    class Off:
        name = "local"
        def generate(self, *a): raise AIUnavailable("off")
    r = Brain(Router(Off(), Evil())).handle("zzz please do the thing for everyone right now today", Context())
    assert r["agent"] == "library_assistant"


def test_status_exposes_no_secret(client):
    assert "test-key-not-real" not in json.dumps(client.get("/api/v2/agents").json())
