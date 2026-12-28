"""Configuration. Reads <project>/.env (V1 documented it but never loaded it)."""
from __future__ import annotations
import os, secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path = ROOT / ".env") -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()


def env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


def env_bool(name: str, default: bool = False) -> bool:
    v = os.getenv(name)
    return default if v is None else v.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, ""))
    except ValueError:
        return default


def data_dir() -> Path:
    # On Vercel/serverless the filesystem is read-only except /tmp
    default = "/tmp/slr1-data" if os.getenv("VERCEL") else str(ROOT / "data")
    d = Path(env("SLR1_DATA_DIR") or default)
    d.mkdir(parents=True, exist_ok=True)
    return d


def database_url() -> str:
    return env("DATABASE_URL") or f"sqlite:///{(data_dir() / 'slr1.db').as_posix()}"


def secret_key() -> bytes:
    """SLR1_SECRET_KEY / SECRET_KEY, or a random key generated once in data/ (never shipped)."""
    key = env("SLR1_SECRET_KEY") or env("SECRET_KEY")
    if key:
        return key.encode()
    try:
        f = data_dir() / "secret.key"
        if not f.exists():
            f.write_text(secrets.token_hex(32))
            try:
                f.chmod(0o600)
            except OSError:
                pass
        return f.read_text().strip().encode()
    except OSError:
        # Read-only FS (e.g. Vercel) - fall back to ephemeral key (set SECRET_KEY in prod)
        return secrets.token_hex(32).encode()
