import json


def test_stories_endpoint_uses_verified_library_card_by_default(client):
    r = client.get("/api/v2/stories")
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 1 and "OUANZAR" in items[0]["text_fr"]


def test_stories_endpoint_reads_staff_file(client, tmp_path):
    (tmp_path / "stories.json").write_text(json.dumps([
        {"title_ar": "حكاية", "title_fr": "Une histoire", "text_ar": "نص موثق", "text_fr": "Texte vérifié"}
    ], ensure_ascii=False), encoding="utf-8")
    items = client.get("/api/v2/stories").json()["items"]
    assert items[0]["text_ar"] == "نص موثق" and items[0]["text_fr"] == "Texte vérifié"


def test_map_route_accepts_custom_origin(client, monkeypatch):
    monkeypatch.setenv("LIBRARY_LAT", "34.8367394")
    monkeypatch.setenv("LIBRARY_LON", "0.145")
    base = client.get("/api/v2/map/route", params={"section": "HIS"}).json()
    custom = client.get("/api/v2/map/route", params={"section": "HIS", "x": 2, "y": 2, "floor": 0}).json()
    assert base["cells"][0] != custom["cells"][0] or base["distance_m"] != custom["distance_m"]
    assert client.get("/api/library/info").json()["lat"] == "34.8367394"
