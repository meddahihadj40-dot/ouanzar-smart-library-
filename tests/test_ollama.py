from app.ai.providers import Ollama, Router


def test_ollama_status_and_model_selection(client, librarian, admin, monkeypatch):
    monkeypatch.setattr(Ollama, "healthy", lambda self: True)
    monkeypatch.setattr(Ollama, "installed_models", lambda self: ["qwen2.5:3b", "llama3.2:3b"])
    assert client.get("/api/v2/ollama").status_code in (401, 403)
    d = client.get("/api/v2/ollama", headers=librarian).json()
    assert d["available"] is True and d["installed"] == ["qwen2.5:3b", "llama3.2:3b"]
    assert client.put("/api/v2/ollama", json={"model": "llama3.2:3b"}, headers=librarian).status_code == 200
    assert Router().local.model == "llama3.2:3b"
    assert client.get("/api/v2/ai/status").json()["local"]["model"] == "llama3.2:3b"
    assert client.put("/api/v2/ollama", json={"model": "nope:1"}, headers=librarian).status_code == 404
    assert client.put("/api/v2/ollama", json={"model": ""}, headers=librarian).status_code == 200
    assert Router().local.model in (None, "")


def test_ollama_pull_requires_admin_and_valid_name(client, librarian, admin, monkeypatch):
    assert client.post("/api/v2/ollama/pull", json={"model": "qwen2.5:3b"}).status_code in (401, 403)
    assert client.post("/api/v2/ollama/pull", json={"model": "qwen2.5:3b"}, headers=librarian).status_code in (401, 403)
    assert client.post("/api/v2/ollama/pull", json={"model": "bad;rm"}, headers=admin).status_code == 422
    monkeypatch.setattr("shutil.which", lambda name: None)
    assert client.post("/api/v2/ollama/pull", json={"model": "qwen2.5:3b"}, headers=admin).status_code == 503
