def test_fixed_robot_is_the_default_and_never_moves(client, monkeypatch):
    monkeypatch.delenv("ROBOT_FIXED")
    from app.robot.sim import simulator
    assert client.get("/api/library/info").json()["robot_fixed"] is True
    r = client.post("/api/v2/chat", json={"text": "HIS", "language": "fr", "agent": "navigation", "params": {"section": "HIS", "robot": True}}).json()
    assert r["data"]["robot"] is None and "imulation" not in r["reply"] and r["data"]["route"]["cells"]
    n = client.post("/api/robot/navigate", json={"section": "HIS"}).json()
    assert (n["status"], n["section_code"]) == ("route_only", "HIS")
    assert simulator.status()["moving"] is False


def test_staff_can_switch_mode_and_manage_sections(client, librarian):
    assert client.put("/api/v2/library/info", json={"robot_fixed": True}, headers=librarian).json()["robot_fixed"] is True
    assert client.put("/api/v2/library/info", json={"robot_fixed": False}, headers=librarian).json()["robot_fixed"] is False
    body = {"code": "rel", "name": "العلوم الإسلامية"}
    assert client.put("/api/v2/sections", json=body).status_code in (401, 403)
    assert client.put("/api/v2/sections", json=body, headers=librarian).json() == {"code": "REL", "name": body["name"], "created": True}
    again = client.put("/api/v2/sections", json={"code": "REL", "name": "الدين"}, headers=librarian).json()
    assert again["created"] is False
    assert [s["name"] for s in client.get("/api/library/sections").json()["items"] if s["code"] == "REL"] == ["الدين"]
