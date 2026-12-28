def test_demo_books_removed_but_real_and_edited_ones_kept(client, admin, librarian):
    assert client.delete("/api/v2/admin/demo", headers=librarian).status_code == 403
    assert client.delete("/api/v2/admin/demo").status_code in (401, 403)
    real = client.post("/api/books", json={"title": "Livre réel", "shelf_code": "HIS-100"}, headers=librarian).json()
    first = client.get("/api/books/search", params={"q": "تاريخ الجزائر"}).json()["items"][0]
    client.patch(f"/api/v2/books/{first['id']}", json={"title": "Un vrai titre"}, headers=librarian)
    assert len(client.get("/api/v2/admin/demo", headers=admin).json()["books"]) == 3
    r = client.delete("/api/v2/admin/demo", headers=admin).json()
    assert len(r["removed"]) == 3 and r["backup"]
    titles = [b["title"] for b in client.get("/api/books/search", params={"q": "", "limit": 20}).json()["items"]]
    assert sorted(titles) == sorted(["Livre réel", "Un vrai titre"]), titles
    assert client.delete("/api/v2/admin/demo", headers=admin).json()["removed"] == []
