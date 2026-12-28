import os, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Every test gets its own data directory and no real AI or robot configuration."""
    for k in list(os.environ):
        if k.startswith(("LOAN_", "GEMINI_", "OLLAMA_", "ROBOT_", "LIBRARY_", "SLR1_", "RETENTION_", "PRIVACY_", "DATABASE_URL")):
            monkeypatch.delenv(k)
    monkeypatch.setenv("SLR1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("ROBOT_FIXED", "false")          # older tests exercise the simulator
    from app import db
    from app.security import limiter
    from app.robot.sim import simulator
    from app.robot.physical import physical
    from app.ai.providers import router
    db.init_db()
    limiter.hits.clear()
    simulator.reset()
    physical.disconnect()
    physical.estop_latched = False
    router._health = None
    yield tmp_path


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from main import app
    with TestClient(app) as c:
        yield c


def _login(client, role):
    from app import db, security
    with db.SessionLocal() as s:
        s.add(db.User(username=role, password_hash=security.hash_password("correct-horse-" + role), role=role))
        s.commit()
    r = client.post("/api/v2/auth/login", json={"username": role, "password": "correct-horse-" + role})
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture
def librarian(client):
    return _login(client, "librarian")


@pytest.fixture
def admin(client):
    return _login(client, "admin")
