from datetime import date, timedelta


def test_scan_finds_a_book_by_isbn_with_or_without_hyphens(client):
    for code in ("9780000000001", "978-0-000000-00-1"):
        r = client.get("/api/v2/scan", params={"code": code})
        assert r.status_code == 200 and r.json()["book"]["title"] == "تاريخ الجزائر"
    assert client.get("/api/v2/scan", params={"code": "9999999999999"}).status_code == 404


def test_wishes_are_counted_and_read_by_staff_only(client, librarian):
    for title in ("Nedjma", "  nedjma "):
        assert client.post("/api/v2/wishes", json={"title": title}).status_code == 201
    assert client.get("/api/v2/wishes").status_code in (401, 403)
    items = client.get("/api/v2/wishes", headers=librarian).json()["items"]
    assert len(items) == 1 and items[0]["count"] == 2
    client.delete(f"/api/v2/wishes/{items[0]['id']}", headers=librarian)
    assert client.get("/api/v2/wishes", headers=librarian).json()["items"] == []


def test_registration_respects_places_and_keeps_names_private(client, librarian):
    day = (date.today() + timedelta(days=3)).isoformat()
    body = {"title_ar": "نادي القراءة", "day": day, "capacity": 1}
    assert client.post("/api/v2/activities", json=body).status_code in (401, 403)
    a = client.post("/api/v2/activities", json=body, headers=librarian).json()
    url = f"/api/v2/activities/{a['id']}/register"
    assert client.post(url, json={"name": "Lecteur Essai", "contact": "0550 00 00 00"}).status_code == 201
    assert client.post(url, json={"name": "Lecteur Essai", "contact": "0550000000"}).status_code == 409
    assert client.post(url, json={"name": "Autre Lecteur", "contact": "0661000000"}).status_code == 409   # full
    public = client.get("/api/v2/activities").json()["items"][0]
    assert public["places_left"] == 0 and "Lecteur" not in str(public)
    assert client.get(f"/api/v2/activities/{a['id']}/registrations").status_code in (401, 403)
    assert client.get(f"/api/v2/activities/{a['id']}/registrations", headers=librarian).json()["items"][0]["name"] == "Lecteur Essai"
    client.delete(f"/api/v2/activities/{a['id']}", headers=librarian)
    assert client.get("/api/v2/activities").json()["items"] == []


def test_old_registrations_are_purged(client):
    from app import db, maintenance
    with db.SessionLocal() as s:
        s.add(db.Activity(title_ar="قديم", day=date.today() - timedelta(days=40), capacity=5)); s.commit()
        s.add(db.Registration(activity_id=1, name="abc", contact="1234")); s.commit()
    assert maintenance.purge()["registrations"] == 1


def test_heritage_starts_empty_and_is_staff_written(client, librarian):
    assert client.get("/api/v2/heritage").json()["items"] == []
    body = {"title_ar": "عنوان", "text_ar": "نص تجريبي"}
    assert client.post("/api/v2/heritage", json=body).status_code in (401, 403)
    i = client.post("/api/v2/heritage", json=body, headers=librarian).json()["id"]
    bad = client.post(f"/api/v2/heritage/{i}/image", headers=librarian, files={"image": ("a.jpg", b"not a picture")})
    assert bad.status_code == 422
    png = open("web/ouanzar.webp", "rb").read()
    assert client.post(f"/api/v2/heritage/{i}/image", headers=librarian, files={"image": ("a.webp", png)}).status_code == 200
    assert client.get(f"/api/v2/heritage/{i}/image").headers["content-type"] == "image/jpeg"
    client.delete(f"/api/v2/heritage/{i}", headers=librarian)
    from app import config
    assert not (config.data_dir() / "heritage" / f"{i}.jpg").is_file()
