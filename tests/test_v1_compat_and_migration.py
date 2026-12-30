import os, subprocess, sys, sqlite3
from pathlib import Path
from app import db

FIXTURE = Path(__file__).parent / "fixtures"


def test_upgrade_of_a_real_v1_database(tmp_path, monkeypatch):
    """Build a database with the unmodified V1 code, then open it with V2."""
    path = tmp_path / "old.db"
    script = ("import v1_main as m; m.startup(); "
              "m.create_book(m.BookCreate(title='Livre ajouté en V1', isbn='111', section_code='HIS'))")
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{path.as_posix()}", "PYTHONPATH": str(FIXTURE)}
    # V1 creates <parent of its folder>/data at import; run from a throwaway copy.
    work = tmp_path / "v1" / "backend"
    work.mkdir(parents=True)
    (work / "v1_main.py").write_text((FIXTURE / "v1_main.py").read_text(encoding="utf-8"), encoding="utf-8")
    env["PYTHONPATH"] = str(work)
    subprocess.run([sys.executable, "-c", script], env=env, check=True)
    monkeypatch.setenv("DATABASE_URL", env["DATABASE_URL"])
    db.init_db()
    with db.SessionLocal() as s:
        titles = [b.title for b in s.query(db.Book)]
    assert "Livre ajouté en V1" in titles and len(titles) == 5          # nothing lost, nothing re-seeded
    backups = list(tmp_path.glob("old.db.v1-backup-*"))
    assert len(backups) == 1
    assert "keywords" not in [r[1] for r in sqlite3.connect(backups[0]).execute("PRAGMA table_info(books)")]
    db.init_db()                                                       # idempotent
    assert len(list(tmp_path.glob("old.db.v1-backup-*"))) == 1


def test_v1_public_contract(client):
    assert client.get("/health").json()["status"] == "ok"
    assert "opening_hours" in client.get("/api/library/info").json()
    assert len(client.get("/api/library/sections").json()["items"]) == 5
    r = client.get("/api/books/search").json()
    assert r["count"] == 4 and {"id", "title", "shelf_code", "section_name"} <= r["items"][0].keys()
    book = r["items"][0]["id"]
    assert client.get(f"/api/books/{book}/location").json()["shelf_code"]
    assert client.get("/api/books/abc/location").status_code == 400
    assert client.get("/api/books/999/location").status_code == 404
    assert client.get("/api/quiz/sample?age_group=children").json()["item"]["choices"]
    assert client.post("/api/assistance/request", json={"reason": "aide"}).json()["status"] == "pending"
    nav = client.post("/api/robot/navigate", json={"section": "his"}).json()
    assert nav["physical_motion"] is False and nav["status"] == "simulated_only" and nav["simulation_error"] is None
    assert client.post("/api/robot/navigate", json={"section": "nope"}).status_code == 404
    assert client.post("/api/inventory/scan", json={"barcode": "9780000000001"}).json()["found"]


def test_web_interface_is_served(client):
    html = client.get("/").text
    assert "OUANZAR SMART LIBRARY ROBOT" in html and "/api/v2/ai/live-token" in html
    assert "setAlarm" in html and "getWeather" in html                 # inherited tools kept
    assert "Playables" not in html
    assert client.get("/app.js").status_code == client.get("/app.css").status_code == 200
    assert client.get("/secret.key").status_code == 404
