"""Physical link against a fake device; firmware protocol core compiled on the host."""
import json, shutil, subprocess
from pathlib import Path
import pytest
from app.robot import protocol
from app.robot.physical import physical

ROOT = Path(__file__).resolve().parents[1]
KEY = "k" * 40


def test_protocol_rejects_tamper_replay_and_wrong_session():
    k = KEY.encode()
    f = protocol.encode(k, "move", 5, "s1", left=10, right=10, ms=100)
    assert protocol.decode(k, f, "s1", 4)["left"] == 10
    for frame, sid, last in [(f.replace('"left":10', '"left":40'), "s1", 4), (f, "s1", 5), (f, "s2", 4), ("x" * 10, "s1", 0)]:
        with pytest.raises(protocol.ProtocolError):
            protocol.decode(k, frame, sid, last)


def validate(folder, device="dev1"):
    (folder / "safety_validation.json").write_text(json.dumps({
        "device_id": device, "validated_by": "Test", "estop_button_tested": True, "watchdog_tested": True,
        "wheels_off_ground_test": True, "area_clear_procedure": True}))


def read(ws, sid):
    while True:                                   # skip server heartbeats
        m = protocol.decode(KEY.encode(), ws.receive_text(), sid)
        if m["type"] != "heartbeat":
            return m


def test_physical_mode_is_off_by_default(client, admin):
    r = client.post("/api/v2/robot/move", json={"left": 10, "right": 10, "duration_ms": 100, "confirm": "MOVE"}, headers=admin)
    assert r.status_code == 409 and "not configured" in r.json()["detail"]
    assert client.get("/api/v2/robot/status", headers=admin).json()["telemetry"] is None


def test_full_link(client, admin, librarian, monkeypatch, isolated):
    monkeypatch.setenv("ROBOT_PHYSICAL_ENABLED", "true")
    monkeypatch.setenv("ROBOT_SHARED_KEY", KEY)
    k = KEY.encode()
    move = {"left": 10, "right": 10, "duration_ms": 100, "confirm": "MOVE"}
    with client.websocket_connect("/ws/robot") as ws:
        ws.send_text(protocol.encode(k, "hello", 1, "", device_id="dev1", nonce="n1"))
        hello = protocol.decode(k, ws.receive_text())
        sid = hello["session"]
        assert hello["nonce"] == "n1"
        assert client.post("/api/v2/robot/arm", headers=admin).status_code == 409      # not validated yet
        validate(isolated)
        ws.send_text(protocol.encode(k, "heartbeat", 2, sid))
        assert client.post("/api/v2/robot/move", json=move, headers=admin).status_code == 409   # not armed
        assert client.post("/api/v2/robot/arm", headers=librarian).status_code == 403
        ws.send_text(protocol.encode(k, "heartbeat", 3, sid))
        assert client.post("/api/v2/robot/arm", headers=admin).status_code == 200
        ws.send_text(protocol.encode(k, "heartbeat", 4, sid))
        seq = client.post("/api/v2/robot/move", json=move, headers=admin).json()["seq"]
        cmd = read(ws, sid)
        assert (cmd["type"], cmd["seq"], cmd["left"]) == ("move", seq, 10)
        ws.send_text(protocol.encode(k, "ack", 5, sid, ack=seq, ok=True))
        ws.send_text(protocol.encode(k, "telemetry", 6, sid, battery_mv=11800, estop=False, state="stopped"))
        for _ in range(50):
            s = client.get("/api/v2/robot/status", headers=admin).json()
            if s["telemetry"]:
                break
        assert s["telemetry"]["battery_mv"] == 11800 and s["commands"][-1]["status"] == "accepted"
        assert client.post("/api/v2/robot/estop").json()["emergency_stop"]             # no login needed
        assert read(ws, sid)["type"] == "estop"
        assert client.post("/api/v2/robot/move", json=move, headers=admin).status_code == 409
    for _ in range(50):
        if not physical.connected():
            break
    s = client.get("/api/v2/robot/status", headers=admin).json()
    assert not s["connected"] and s["telemetry"] is None


def test_wrong_key_is_rejected(client, monkeypatch):
    from starlette.websockets import WebSocketDisconnect
    monkeypatch.setenv("ROBOT_PHYSICAL_ENABLED", "true")
    monkeypatch.setenv("ROBOT_SHARED_KEY", KEY)
    with client.websocket_connect("/ws/robot") as ws:
        ws.send_text(protocol.encode(b"z" * 40, "hello", 1, "", device_id="dev1", nonce="n"))
        with pytest.raises(WebSocketDisconnect):
            ws.receive_text()
    assert physical.device_id is None


@pytest.mark.skipif(not shutil.which("g++") or not Path("/usr/include/openssl/hmac.h").exists(), reason="needs g++ and OpenSSL headers")
def test_firmware_core_matches_server(tmp_path):
    exe = tmp_path / "fw"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Werror", "-I", str(ROOT / "firmware/esp32s3_slr1"),
                    str(ROOT / "tests/firmware_host.cpp"), "-o", str(exe), "-lcrypto"], check=True)
    k = KEY.encode()
    E = lambda t, n, **kw: protocol.encode(k, t, n, "s1", **kw)
    move = E("move", 1, left=20, right=-20, ms=500)
    lines = [
        (1000, move), (1100, move),                                  # accepted, then replay
        (1200, move.replace('"left":20', '"left":40')),              # tampered
        (1700, "TICK"),                                              # command expired
        (1800, E("move", 2, left=90, right=0, ms=100)),              # out of range
        (1900, E("move", 3, left=10, right=10, ms=1000)), (2950, "TICK"),   # heartbeat lost
        (3000, E("estop", 4)), (3100, E("move", 5, left=10, right=10, ms=100)),
        (3200, E("estop_reset", 6)), (3300, E("move", 7, left=10, right=10, ms=100)),
    ]
    out = subprocess.run([str(exe), KEY, "s1"], input="".join(f"{t} {f}\n" for t, f in lines),
                         capture_output=True, text=True, check=True).stdout.splitlines()
    assert out[:-1] == ["1 - 20 -20 0", "0 replay 20 -20 0", "0 signature 20 -20 0", "1 - 0 0 0", "0 range 0 0 0",
                        "1 - 10 10 0", "1 - 0 0 0", "1 - 0 0 1", "0 estop 0 0 1", "1 - 0 0 0", "1 - 10 10 0"]
    assert protocol.decode(k, out[-1], "s1", 0)["ack"] == 7       # frame signed by C++, verified by Python
