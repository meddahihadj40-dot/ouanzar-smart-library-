def test_library_card_is_editable_by_staff_and_used_by_chat(client, librarian):
    body = {"address": "Adresse d'essai, Saïda", "opening_hours": "Dim–Jeu 9h–17h"}
    assert client.put("/api/v2/library/info", json=body).status_code in (401, 403)
    assert client.put("/api/v2/library/info", json=body, headers=librarian).status_code == 200
    info = client.get("/api/library/info").json()
    assert (info["address"], info["opening_hours"]) == (body["address"], body["opening_hours"])
    assert "OUANZAR" in info["name"]                                  # untouched fields keep their default
    reply = client.post("/api/v2/chat", json={"text": "quels sont les horaires ?", "language": "fr"}).json()["reply"]
    assert "Dim–Jeu 9h–17h" in reply
    # an empty field goes back to the default, unknown fields are refused
    client.put("/api/v2/library/info", json={"address": ""}, headers=librarian)
    assert client.get("/api/library/info").json()["address"].startswith("Adresse à renseigner")
    assert client.put("/api/v2/library/info", json={"role": "admin"}, headers=librarian).status_code == 422
