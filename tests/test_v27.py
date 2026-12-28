from datetime import date


def test_monthly_report_counts_and_is_staff_only(client, librarian):
    month = date.today().strftime("%Y-%m")
    client.post("/api/v2/chat", json={"text": "livre zzqxw introuvable", "language": "fr"})
    client.post("/api/v2/feedback", json={"rating": 3})
    client.post("/api/assistance/request", json={"reason": "essai"})
    assert client.get("/api/v2/report", params={"month": month}).status_code in (401, 403)
    r = client.get("/api/v2/report", params={"month": month}, headers=librarian).json()
    assert r["questions"] >= 1 and r["calls"] == 1 and r["feedback"]["good"] == 1 and r["books_now"] == 4
    assert any("zzqxw" in x["label"] for x in r["not_found"]), r
    old = client.get("/api/v2/report", params={"month": "2020-12"}, headers=librarian).json()
    assert old["questions"] == 0 and old["may_be_incomplete"] is True
    assert client.get("/api/v2/report", params={"month": "2020-13"}, headers=librarian).status_code == 422
