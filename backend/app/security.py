"""Password hashing, signed tokens, roles, rate limiting, audit, redaction."""
from __future__ import annotations
import base64, hashlib, hmac, json, re, secrets, time
from collections import defaultdict, deque
from fastapi import Depends, Header, HTTPException, Request
from . import config
from .db import AuditLog, SessionLocal, User

ROLES = {"visitor": 0, "librarian": 1, "admin": 2}
ITERATIONS = 240_000


def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITERATIONS)
    return f"{salt.hex()}${h.hex()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        salt, h = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), ITERATIONS)
        return hmac.compare_digest(calc.hex(), h)
    except ValueError:
        return False


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def make_token(sub: str, role: str, ttl: int = 3600) -> str:
    body = _b64(json.dumps({"sub": sub, "role": role, "exp": int(time.time()) + ttl}).encode())
    return body + "." + _b64(hmac.new(config.secret_key(), body.encode(), hashlib.sha256).digest())


def read_token(token: str) -> dict | None:
    try:
        body, sig = token.split(".")
        good = _b64(hmac.new(config.secret_key(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig.encode(), good.encode()):
            return None
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        return data if data["exp"] > time.time() else None
    except (ValueError, KeyError):
        return None


def principal(authorization: str | None = Header(default=None)) -> dict:
    if not authorization:
        return {"sub": "visitor", "role": "visitor"}
    data = read_token(authorization.removeprefix("Bearer ").strip())
    if not data:
        raise HTTPException(401, "Invalid or expired token")
    if data["role"] != "reader":
        # Re-check the account so that disabling a user takes effect immediately.
        with SessionLocal() as db:
            u = db.query(User).filter_by(username=data["sub"], active=True).first()
            if not u:
                raise HTTPException(401, "Account disabled")
            data["role"] = u.role
    return data


def require(role: str):
    def dep(p: dict = Depends(principal)) -> dict:
        if ROLES.get(p["role"], 0) < ROLES[role]:
            raise HTTPException(401 if p["role"] == "visitor" else 403, f"Role '{role}' required")
        return p
    return dep


class RateLimiter:
    """In-memory sliding window; adequate for one server process."""
    def __init__(self):
        self.hits: dict[str, deque] = defaultdict(deque)

    def check(self, key: str, limit: int, window: int = 60) -> None:
        t = time.monotonic()
        q = self.hits[key]
        while q and q[0] <= t - window:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, "Too many requests", headers={"Retry-After": str(window)})
        q.append(t)
        if len(self.hits) > 5000:
            self.hits = defaultdict(deque, {k: v for k, v in self.hits.items() if v and v[-1] > t - window})


limiter = RateLimiter()


def limit(name: str, per_minute: int):
    def dep(request: Request):
        ip = request.client.host if request.client else "?"
        limiter.check(f"{name}:{ip}", per_minute)
    return dep


def audit(actor: str, action: str, target: str = "") -> None:
    with SessionLocal() as db:
        db.add(AuditLog(actor=actor[:80], action=action[:80], target=target[:200]))
        db.commit()


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_DIGITS = re.compile(r"(?<!\w)\+?\d[\d\s.\-]{6,}\d")


def redact(s: str) -> str:
    return _DIGITS.sub("[number]", _EMAIL.sub("[email]", s))[:300]
