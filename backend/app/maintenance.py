"""Backup and data-retention jobs (run by the server or an operator, never by an AI agent)."""
from __future__ import annotations
import shutil, sqlite3
from datetime import timedelta
from pathlib import Path
from sqlalchemy import delete, select
from . import config, db


def retention_days(name: str, default: int) -> int:
    return max(1, config.env_int(name, default))


def purge() -> dict:
    out = {}
    rules = [(db.Interaction, db.Interaction.created_at, "RETENTION_INTERACTIONS_DAYS", 90),
             (db.BookRequest, db.BookRequest.created_at, "RETENTION_INTERACTIONS_DAYS", 90),
             (db.Feedback, db.Feedback.created_at, "RETENTION_FEEDBACK_DAYS", 365),
             (db.AuditLog, db.AuditLog.created_at, "RETENTION_AUDIT_DAYS", 365),
             (db.Loan, db.Loan.returned_at, "RETENTION_LOANS_DAYS", 365)]
    with db.SessionLocal() as s:
        for model, col, var, default in rules:
            cutoff = db.now() - timedelta(days=retention_days(var, default))
            out[model.__tablename__] = s.execute(delete(model).where(col < cutoff)).rowcount
        A = db.AssistanceRequest
        cutoff = db.now() - timedelta(days=retention_days("RETENTION_ASSISTANCE_DAYS", 90))
        out[A.__tablename__] = s.execute(delete(A).where(A.created_at < cutoff, A.status == "done")).rowcount
        old = select(db.Activity.id).where(db.Activity.day < db.now().date() - timedelta(days=30))
        out["registrations"] = s.execute(delete(db.Registration).where(db.Registration.activity_id.in_(old))).rowcount
        s.commit()
    return out


def backup(keep: int = 14) -> Path:
    src = db.sqlite_path()
    if not src:
        raise RuntimeError("Built-in backup covers SQLite only; use pg_dump for PostgreSQL.")
    folder = config.data_dir() / "backups"
    folder.mkdir(exist_ok=True)
    dest = folder / f"slr1-{db.now():%Y%m%d-%H%M%S-%f}.db"
    a, b = sqlite3.connect(src), sqlite3.connect(dest)
    try:
        a.backup(b)
    finally:
        a.close(); b.close()
    for old in sorted(folder.glob("slr1-*.db"))[:-keep]:
        old.unlink()
    return dest


def disk_free_mb() -> int:
    return shutil.disk_usage(config.data_dir()).free // 1_000_000
