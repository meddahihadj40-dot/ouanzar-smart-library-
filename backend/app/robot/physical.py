"""Physical robot link over WebSocket (the ESP32-S3 connects to the Raspberry Pi).

Movement is refused unless ALL of these hold:
  1. ROBOT_PHYSICAL_ENABLED=true            (configured)
  2. ROBOT_SHARED_KEY >= 32 chars and the device passed the signed handshake (authenticated)
  3. data/safety_validation.json signed off by a named person for this device (validated)
  4. a recent heartbeat, no emergency stop, and an admin who armed the link in the last 60 s
No telemetry is ever invented: unknown values are null.
"""
from __future__ import annotations
import json, secrets, time
from .. import config
from . import protocol
from .hal import RobotDriver

HEARTBEAT_TIMEOUT = 1.5
ARM_SECONDS = 60
ACK_TIMEOUT = 2.0


class SafetyError(PermissionError):
    pass


class PhysicalRobot(RobotDriver):
    mode = "physical"

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.disconnect()
        self.estop_latched = False

    # -- configuration ---------------------------------------------------
    def key(self) -> bytes:
        return config.env("ROBOT_SHARED_KEY").encode()

    def enabled(self) -> bool:
        return config.env_bool("ROBOT_PHYSICAL_ENABLED") and len(self.key()) >= 32

    def safety_record(self) -> dict | None:
        try:
            r = json.loads((config.data_dir() / "safety_validation.json").read_text(encoding="utf-8"))
            ok = all(r.get(k) is True for k in ("estop_button_tested", "watchdog_tested", "wheels_off_ground_test", "area_clear_procedure"))
            return r if ok and str(r.get("validated_by", "")).strip() and r.get("device_id") == self.device_id else None
        except (OSError, ValueError, AttributeError):
            return None

    # -- link ------------------------------------------------------------
    def disconnect(self) -> None:
        self.send = None
        self.device_id = None
        self.sid = ""
        self.rx_seq = -1
        self.tx_seq = 0
        self.telemetry: dict | None = None
        self.last_heartbeat = None
        self.armed_until = 0.0
        self.pending: dict[int, dict] = {}

    def handshake(self, frame: str, send) -> str:
        """First frame must be a signed 'hello'. Returns the signed 'welcome' carrying a fresh session id."""
        if not self.enabled():
            raise SafetyError("physical mode disabled")
        msg = protocol.decode(self.key(), frame, sid="")
        if msg["type"] != "hello" or not msg.get("device_id"):
            raise protocol.ProtocolError("hello expected")
        if self.send is not None and self.connected():
            raise SafetyError("another device is already connected")
        self.disconnect()
        self.send, self.device_id, self.sid = send, str(msg["device_id"])[:40], secrets.token_hex(8)
        self.rx_seq = msg["seq"]
        self.last_heartbeat = self.clock()
        return protocol.encode(self.key(), "welcome", 0, "", session=self.sid, nonce=str(msg.get("nonce", ""))[:32])

    def receive(self, frame: str) -> dict:
        msg = protocol.decode(self.key(), frame, sid=self.sid, last_seq=self.rx_seq)
        self.rx_seq = msg["seq"]
        if msg["type"] in ("heartbeat", "telemetry", "ack"):
            self.last_heartbeat = self.clock()
        if msg["type"] == "telemetry":
            self.telemetry = {k: msg[k] for k in ("battery_mv", "obstacle_cm", "state", "estop") if k in msg}
            if msg.get("estop"):
                self.estop_latched, self.armed_until = True, 0.0
        elif msg["type"] == "ack" and msg.get("ack") in self.pending:
            self.pending[msg["ack"]].update(status="accepted" if msg.get("ok") else "rejected", reason=msg.get("reason", ""))
        return msg

    def connected(self) -> bool:
        return self.send is not None and self.last_heartbeat is not None and self.clock() - self.last_heartbeat < HEARTBEAT_TIMEOUT

    def frame(self, type_: str, **payload) -> tuple[int, str]:
        self.tx_seq += 1
        return self.tx_seq, protocol.encode(self.key(), type_, self.tx_seq, self.sid, **payload)

    async def _command(self, type_: str, **payload) -> int:
        seq, frame = self.frame(type_, **payload)
        self.pending[seq] = {"type": type_, "status": "sent", "at": self.clock()}
        while len(self.pending) > 50:
            self.pending.pop(next(iter(self.pending)))
        await self.send(frame)
        return seq

    async def heartbeat(self) -> None:
        if self.send:
            await self.send(self.frame("heartbeat")[1])

    # -- commands --------------------------------------------------------
    def blockers(self) -> list[str]:
        out = []
        if not self.enabled():
            out.append("not configured (ROBOT_PHYSICAL_ENABLED and ROBOT_SHARED_KEY)")
        if not self.connected():
            out.append("no authenticated device with a live heartbeat")
        if not self.safety_record():
            out.append("safety validation file missing or incomplete")
        if self.estop_latched:
            out.append("emergency stop latched")
        return out

    def arm(self) -> None:
        if self.blockers():
            raise SafetyError("; ".join(self.blockers()))
        self.armed_until = self.clock() + ARM_SECONDS

    async def move(self, left: int, right: int, duration_ms: int) -> int:
        reasons = self.blockers()
        if self.clock() >= self.armed_until:
            reasons.append("not armed by an administrator")
        if reasons:
            raise SafetyError("; ".join(reasons))
        clamp = lambda v, lo, hi: max(lo, min(hi, int(v)))
        return await self._command("move", left=clamp(left, -40, 40), right=clamp(right, -40, 40), ms=clamp(duration_ms, 50, 1000))

    async def stop_async(self, emergency: bool) -> int | None:
        """Stop is always allowed; no precondition may block it."""
        self.armed_until = 0.0
        if emergency:
            self.estop_latched = True
        if not self.send:
            return None
        return await self._command("estop" if emergency else "stop")

    async def reset_estop(self) -> None:
        self.estop_latched = False
        if self.send:
            await self._command("estop_reset")

    def stop(self) -> dict:
        self.armed_until = 0.0
        return self.status()

    def estop(self) -> dict:
        self.armed_until, self.estop_latched = 0.0, True
        return self.status()

    def status(self) -> dict:
        t = self.telemetry if self.connected() else None
        for c in self.pending.values():
            if c["status"] == "sent" and self.clock() - c["at"] > ACK_TIMEOUT:
                c["status"] = "timeout"
        return {"mode": self.mode, "simulated": False, "enabled": self.enabled(), "connected": self.connected(),
                "device_id": self.device_id, "armed": self.clock() < self.armed_until,
                "emergency_stop": self.estop_latched, "telemetry": t, "blockers": self.blockers(),
                "commands": [{"seq": k, "type": v["type"], "status": v["status"]} for k, v in list(self.pending.items())[-5:]]}


physical = PhysicalRobot()
