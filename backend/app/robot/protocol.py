"""SL-R1 wire protocol v1 (shared with firmware/esp32s3_slr1/protocol.h).

Frame:  <hmac_sha256_hex>|<compact JSON>
The HMAC covers the exact JSON bytes, so both ends never need to re-serialise.
Fields: v, type, seq (strictly increasing per direction), sid (session nonce), + payload.
"""
from __future__ import annotations
import hashlib, hmac, json

VERSION = 1
TYPES = {"hello", "welcome", "heartbeat", "move", "stop", "estop", "estop_reset", "ack", "telemetry"}
MAX_FRAME = 768


class ProtocolError(ValueError):
    pass


def sign(key: bytes, body: str) -> str:
    return hmac.new(key, body.encode(), hashlib.sha256).hexdigest()


def encode(key: bytes, type_: str, seq: int, sid: str, **payload) -> str:
    if type_ not in TYPES:
        raise ProtocolError("unknown type")
    body = json.dumps({"v": VERSION, "type": type_, "seq": seq, "sid": sid, **payload}, separators=(",", ":"))
    frame = f"{sign(key, body)}|{body}"
    if len(frame) > MAX_FRAME:
        raise ProtocolError("frame too long")
    return frame


def decode(key: bytes, frame: str, sid: str | None = None, last_seq: int = -1) -> dict:
    if len(frame) > MAX_FRAME or len(frame) < 66 or frame[64] != "|":
        raise ProtocolError("malformed frame")
    mac, body = frame[:64], frame[65:]
    if not hmac.compare_digest(mac.encode(), sign(key, body).encode()):
        raise ProtocolError("bad signature")
    try:
        msg = json.loads(body)
        if msg["v"] != VERSION or msg["type"] not in TYPES:
            raise ProtocolError("unsupported version or type")
        if sid is not None and msg["sid"] != sid:
            raise ProtocolError("wrong session")
        if not isinstance(msg["seq"], int) or msg["seq"] <= last_seq:
            raise ProtocolError("replayed or out-of-order frame")
    except (KeyError, TypeError, json.JSONDecodeError) as e:
        raise ProtocolError("invalid body") from e
    return msg
