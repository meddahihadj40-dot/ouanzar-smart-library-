import csv, io, sqlite3
from datetime import timedelta
import cv2
import numpy as np
import pytest
from app import db, libmap, vision
from app.agents.base import Context
from app.brain import Brain


@pytest.mark.parametrize("text,agent", [
    ("نحوس على كتاب تاع تاريخ الجزائر", "book_search"),
    ("كاش قصة للأطفال", "book_search"),
    ("وديني لقسم العلوم", "navigation"),
    ("وين راه قسم التاريخ", "navigation"),
    ("واش تنصحني نقرا", "recommendation"),
    ("وقتاش تفتحو", "library_assistant"),
    ("عيطلي لواحد من فضلك", "reader_services"),
])
def test_darija_routing(text, agent):
    r = Brain().handle(text, Context())
    assert (r["agent"], r["language"]) == (agent, "ar"), r


def test_darija_search_finds_the_book():
    r = Brain().handle("نحوس على كتاب تاع تاريخ الجزائر", Context())
    assert r["data"]["books"][0]["title"] == "تاريخ الجزائر" and not r["data"]["partial"]


def test_edit_book(client, librarian):
    assert client.patch("/api/v2/books/1", json={"availability": "Retiré"}).status_code == 401
    r = client.patch("/api/v2/books/1", json={"availability": "Retiré", "section_code": "SCI"}, headers=librarian).json()
    assert r["availability"] == "Retiré" and r["section_code"] == "SCI" and r["title"] == "تاريخ الجزائر"
    assert client.patch("/api/v2/books/1", json={"isbn": "9780000000002"}, headers=librarian).status_code == 409
    assert client.patch("/api/v2/books/999", json={}, headers=librarian).status_code == 404


def test_export_round_trip_and_formula_guard(client, librarian):
    client.post("/api/books", json={"title": "=1+1", "section_code": "SCI"}, headers=librarian)
    raw = client.get("/api/v2/books/export", headers=librarian).content
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))
    assert len(rows) == 5 and any(r["title"] == "'=1+1" for r in rows) and all("audience" in r for r in rows)


def test_cover_upload_then_recognition(client, librarian):
    rng = np.random.default_rng(3)
    img = np.full((420, 300), 255, np.uint8)
    for _ in range(90):
        x, y = int(rng.integers(0, 260)), int(rng.integers(0, 380))
        cv2.rectangle(img, (x, y), (x + 35, y + 30), int(rng.integers(0, 200)), -1)
    data = cv2.imencode(".png", img)[1].tobytes()
    assert client.post("/api/v2/books/2/cover", files={"image": ("c.png", data)}, headers=librarian).json()["saved"]
    assert client.post("/api/v2/vision/cover", files={"image": ("c.png", data)}).json()["book_id"] == 2


def test_due_dates_and_overdue(client, librarian):
    client.post("/api/v2/readers", json={"card_code": "C-0002", "pin": "1234"}, headers=librarian)
    assert client.post("/api/v2/loans", json={"card_code": "C-0002", "book_id": 2}, headers=librarian).json()["due_at"]
    assert client.get("/api/v2/loans/active", headers=librarian).json()["overdue"] == 0
    with db.SessionLocal() as s:
        s.query(db.Loan).update({"due_at": db.now() - timedelta(days=2)}); s.commit()
    assert client.get("/api/v2/loans/active", headers=librarian).json()["overdue"] == 1
    assert client.get("/api/v2/loans/active").status_code == 401


def test_upgrade_from_v2_0_loans_table(isolated):
    path = isolated / "slr1.db"
    con = sqlite3.connect(path)
    con.execute("ALTER TABLE loans DROP COLUMN due_at"); con.commit(); con.close()
    db.init_db()
    cols = [r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(loans)")]
    assert "due_at" in cols and list(isolated.glob("slr1.db.v2.0-backup-*"))


def test_shelf_label_sheet_is_readable(client, librarian):
    png = client.get("/api/v2/labels/shelves.png", headers=librarian).content
    assert sorted(vision.analyze(png)["shelves"]) == ["CHD-001", "HIS-001", "LIT-001", "SCI-001"]


def test_map_editor(client, librarian, admin):
    data = client.get("/api/v2/map").json()
    assert client.put("/api/v2/map", json=data, headers=librarian).status_code == 403
    assert client.put("/api/v2/map", json=data, headers=admin).json() == {"saved": True, "not_accessible": []}
    bad = {**data, "points": {**data["points"], "HIS": {"floor": 0, "x": 0, "y": 0}}}
    r = client.put("/api/v2/map", json=bad, headers=admin)
    assert r.status_code == 422 and "HIS" in r.json()["detail"]
    ragged = {**data, "floors": [{"id": 0, "name": "x", "grid": ["###", "#.", "###"]}]}
    assert client.put("/api/v2/map", json=ragged, headers=admin).status_code == 422
    assert libmap.load().data.get("demo") is None
