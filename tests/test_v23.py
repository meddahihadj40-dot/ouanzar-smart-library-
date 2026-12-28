from datetime import date, timedelta


def test_announcements_dates_and_permissions(client, librarian):
    body = {"title_ar": "ورشة القراءة", "title_fr": "Atelier lecture"}
    assert client.post("/api/v2/announcements", json=body).status_code in (401, 403)
    a = client.post("/api/v2/announcements", json=body, headers=librarian)
    assert a.status_code == 201
    old = {"title_fr": "Passée", "ends": str(date.today() - timedelta(days=1))}
    later = {"title_fr": "Future", "starts": str(date.today() + timedelta(days=1))}
    for b in (old, later):
        assert client.post("/api/v2/announcements", json=b, headers=librarian).status_code == 201
    assert [x["title_fr"] for x in client.get("/api/v2/announcements").json()["items"]] == ["Atelier lecture"]
    client.patch(f"/api/v2/announcements/{a.json()['id']}", json={"active": False}, headers=librarian)
    assert client.get("/api/v2/announcements").json()["items"] == []
    assert len(client.get("/api/v2/announcements/all", headers=librarian).json()["items"]) == 3
    assert client.post("/api/v2/announcements", json={}, headers=librarian).status_code == 422


def test_feedback_is_anonymous_counted_and_limited(client, librarian):
    for r in (3, 3, 1):
        assert client.post("/api/v2/feedback", json={"rating": r}).status_code == 201
    assert client.post("/api/v2/feedback", json={"rating": 9}).status_code == 422
    s = client.get("/api/v2/feedback/summary", headers=librarian).json()
    assert (s["total"], s["good"], s["bad"]) == (3, 2, 1)
    assert client.get("/api/v2/feedback/summary").status_code in (401, 403)
    assert 429 in [client.post("/api/v2/feedback", json={"rating": 2}).status_code for _ in range(12)]
