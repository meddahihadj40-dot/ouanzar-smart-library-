from datetime import timedelta
from app import db, maintenance, security


def test_writes_need_staff(client, librarian):
    assert client.post("/api/books", json={"title": "x"}).status_code == 401
    assert client.post("/api/books", json={"title": "x"}, headers=librarian).status_code == 200
    assert client.get("/api/v2/admin/audit", headers=librarian).status_code == 403
    assert client.post("/api/v2/users", json={"username": "evil", "password": "0123456789", "role": "admin"}, headers=librarian).status_code == 403
    assert client.get("/api/v2/admin/dashboard").status_code == 401


def test_tampered_expired_and_disabled_tokens(client, librarian):
    t = librarian["Authorization"].split()[1]
    assert client.get("/api/v2/assistance", headers={"Authorization": "Bearer " + t[:-2] + "xx"}).status_code == 401
    old = security.make_token("librarian", "librarian", ttl=-1)
    assert client.get("/api/v2/assistance", headers={"Authorization": "Bearer " + old}).status_code == 401
    forged = security.make_token("librarian", "admin")          # role is re-read from the database
    assert client.get("/api/v2/admin/audit", headers={"Authorization": "Bearer " + forged}).status_code == 403
    with db.SessionLocal() as s:
        s.query(db.User).filter_by(username="librarian").update({"active": False}); s.commit()
    assert client.get("/api/v2/assistance", headers=librarian).status_code == 401


def test_login_rate_limit_and_audit(client):
    codes = [client.post("/api/v2/auth/login", json={"username": "a", "password": "b"}).status_code for _ in range(10)]
    assert codes[:8] == [401] * 8 and codes[-1] == 429
    with db.SessionLocal() as s:
        assert s.query(db.AuditLog).filter_by(action="login.failed").count() == 8


def test_cors_is_not_open(client):
    r = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers


def test_reader_history_needs_consent(client, librarian):
    client.post("/api/v2/readers", json={"card_code": "C-0001", "pin": "4321"}, headers=librarian)
    assert client.post("/api/v2/loans", json={"card_code": "C-0001", "book_id": 1}, headers=librarian).status_code == 200
    assert client.post("/api/v2/loans", json={"card_code": "C-0001", "book_id": 1}, headers=librarian).status_code == 409
    assert client.post("/api/v2/reader/login", json={"card_code": "C-0001", "pin": "0000"}).status_code == 401
    tok = {"Authorization": "Bearer " + client.post("/api/v2/reader/login", json={"card_code": "C-0001", "pin": "4321"}).json()["token"]}
    assert client.get("/api/v2/recommend", headers=tok).json()["items"] == []
    client.post("/api/v2/reader/consent?history=true", headers=tok)
    client.get("/api/v2/recommend", headers=tok)
    loans = client.post("/api/v2/chat", json={"text": "my loans"}, headers=tok).json()
    assert len(loans["data"]["loans"]) == 1
    assert client.get("/api/v2/assistance", headers=tok).status_code == 403
    assert client.post("/api/v2/loans/1/return", headers=librarian).json()["returned"]


def test_csv_import(client, librarian):
    data = "title;author;isbn;section_code\nكتاب مستورد;مؤلف;222;SCI\nDoublon;a;222;SCI\n;sans titre;333;SCI\n".encode("utf-8-sig")
    r = client.post("/api/v2/books/import", files={"file": ("c.csv", data, "text/csv")}, headers=librarian).json()
    assert r["added"] == 1 and r["error_count"] == 2
    assert client.get("/api/books/search?q=مستورد").json()["count"] == 1


def test_inventory_never_modifies_catalogue(client, librarian):
    r = client.post("/api/v2/inventory/scan", json={"code": "9780000000001", "shelf": "LIT-001"}, headers=librarian).json()
    assert r["result"] == "misplaced"
    assert client.post("/api/inventory/scan", json={"barcode": "9780000000001"}).json()["shelf_code"] == "HIS-001"


def test_dashboard(client, librarian):
    client.post("/api/v2/chat", json={"text": "أريد كتابا عن تاريخ الجزائر"})
    client.post("/api/v2/chat", json={"text": "أريد كتابا عن الفلك"})
    d = client.get("/api/v2/admin/dashboard", headers=librarian).json()
    assert d["total"] == 2 and d["most_requested_books"] and len(d["unanswered"]) == 1
    assert d["searched_categories"] and d["ai"]["mode"] == "basic"


def test_backup_and_retention(client, admin):
    assert client.post("/api/v2/admin/backup", headers=admin).json()["file"].endswith(".db")
    with db.SessionLocal() as s:
        s.add(db.Interaction(agent="a", intent="i", language="fr", created_at=db.now() - timedelta(days=400)))
        s.commit()
    assert maintenance.purge()["interactions"] == 1
