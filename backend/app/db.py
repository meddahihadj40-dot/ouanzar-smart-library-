"""Models and in-place upgrade of a V1.x database (additive only, with backup)."""
from __future__ import annotations
import shutil
from datetime import date, datetime, timezone
from typing import Optional
from sqlalchemy import (Boolean, Date, DateTime, ForeignKey, Integer, String, Text, create_engine,
                        inspect, select, text)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from . import config


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Section(Base):
    __tablename__ = "sections"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    location: Mapped[str] = mapped_column(String(240), default="À préciser")
    books: Mapped[list["Book"]] = relationship(back_populates="section")


class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    isbn: Mapped[Optional[str]] = mapped_column(String(32), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    author: Mapped[str] = mapped_column(String(240), default="Auteur inconnu", index=True)
    subject: Mapped[str] = mapped_column(String(300), default="")
    language: Mapped[str] = mapped_column(String(40), default="ar")
    publisher: Mapped[str] = mapped_column(String(200), default="")
    publication_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    shelf_code: Mapped[str] = mapped_column(String(80), default="À définir")
    availability: Mapped[str] = mapped_column(String(50), default="À vérifier")
    section_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sections.id"), nullable=True)
    keywords: Mapped[str] = mapped_column(String(400), default="")   # V2
    audience: Mapped[str] = mapped_column(String(30), default="all")  # V2: all|6-8|9-11|12-15|adult
    section: Mapped[Optional[Section]] = relationship(back_populates="books")


class AssistanceRequest(Base):
    __tablename__ = "assistance_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class RobotRequest(Base):
    __tablename__ = "robot_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    section: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(40), default="simulated_only")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(60), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))  # librarian | admin
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Reader(Base):
    """Pseudonymous reader card: no name, no birth date."""
    __tablename__ = "readers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    card_code: Mapped[str] = mapped_column(String(40), unique=True)
    pin_hash: Mapped[str] = mapped_column(String(200))
    history_consent: Mapped[bool] = mapped_column(Boolean, default=False)


class Loan(Base):
    __tablename__ = "loans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reader_id: Mapped[int] = mapped_column(ForeignKey("readers.id"), index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"))
    borrowed_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    returned_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    due_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)     # V2.1


class InventoryScan(Base):
    __tablename__ = "inventory_scans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64))
    book_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    shelf_seen: Mapped[str] = mapped_column(String(80), default="")
    result: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Interaction(Base):
    """Analytics. Query text is redacted; never stored for children's mode."""
    __tablename__ = "interactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    agent: Mapped[str] = mapped_column(String(40), index=True)
    intent: Mapped[str] = mapped_column(String(40))
    language: Mapped[str] = mapped_column(String(8))
    query: Mapped[str] = mapped_column(String(300), default="")
    provider: Mapped[str] = mapped_column(String(20), default="rules")
    answered: Mapped[bool] = mapped_column(Boolean, default=True)
    detail: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class BookRequest(Base):
    __tablename__ = "book_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    book_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Announcement(Base):
    """Library news and activities shown on the robot screen. Hidden, never deleted."""
    __tablename__ = "announcements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title_ar: Mapped[str] = mapped_column(String(300), default="")
    title_fr: Mapped[str] = mapped_column(String(300), default="")
    starts: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    ends: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Feedback(Base):
    """One touch on the robot screen. No name, no text, no identifier."""
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rating: Mapped[int] = mapped_column(Integer)
    language: Mapped[str] = mapped_column(String(8))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class FeedbackReason(Base):
    """Why a visitor was unhappy, chosen from three fixed reasons. No name, no free text."""
    __tablename__ = "feedback_reasons"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reason: Mapped[str] = mapped_column(String(20))
    language: Mapped[str] = mapped_column(String(8))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Wish(Base):
    """A book visitors could not find. Title and author only, with a counter."""
    __tablename__ = "wishes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(200), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str] = mapped_column(String(120), default="")
    count: Mapped[int] = mapped_column(Integer, default=1)


class Activity(Base):
    __tablename__ = "activities"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title_ar: Mapped[str] = mapped_column(String(200), default="")
    title_fr: Mapped[str] = mapped_column(String(200), default="")
    day: Mapped[date] = mapped_column(Date)
    time: Mapped[str] = mapped_column(String(40), default="")
    capacity: Mapped[int] = mapped_column(Integer)


class Registration(Base):
    """Name and contact only; purged 30 days after the activity."""
    __tablename__ = "registrations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(Integer, index=True)
    name: Mapped[str] = mapped_column(String(100))
    contact: Mapped[str] = mapped_column(String(40))


class Heritage(Base):
    __tablename__ = "heritage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title_ar: Mapped[str] = mapped_column(String(200))
    title_fr: Mapped[str] = mapped_column(String(200), default="")
    text_ar: Mapped[str] = mapped_column(Text)
    text_fr: Mapped[str] = mapped_column(Text, default="")
    credit: Mapped[str] = mapped_column(String(200), default="")


class Setting(Base):
    """Values edited by the staff (library address, opening hours…)."""
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(String(600), default="")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(80))
    target: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


engine = None
SessionLocal = sessionmaker(autoflush=False, expire_on_commit=False)


def sqlite_path():
    url = config.database_url()
    return url.removeprefix("sqlite:///") if url.startswith("sqlite:///") else None


def init_db() -> None:
    global engine
    url = config.database_url()
    args = {"check_same_thread": False} if url.startswith("sqlite") else {"sslmode": "require"}
    if engine is not None:
        engine.dispose()
    from sqlalchemy.pool import NullPool
    engine = create_engine(url, connect_args=args, poolclass=NullPool, pool_pre_ping=True)
    SessionLocal.configure(bind=engine)
    migrate()
    seed()


def migrate() -> None:
    insp = inspect(engine)
    if insp.has_table("books"):
        cols = {c["name"] for c in insp.get_columns("books")}
        missing = [c for c in ("keywords", "audience") if c not in cols]
        if missing:
            path = sqlite_path()
            if path:
                shutil.copy2(path, f"{path}.v1-backup-{now():%Y%m%d%H%M%S}")
            ddl = {"keywords": "VARCHAR(400) NOT NULL DEFAULT ''",
                   "audience": "VARCHAR(30) NOT NULL DEFAULT 'all'"}
            with engine.begin() as con:
                for c in missing:
                    con.execute(text(f"ALTER TABLE books ADD COLUMN {c} {ddl[c]}"))
    if insp.has_table("loans") and "due_at" not in {c["name"] for c in insp.get_columns("loans")}:
        path = sqlite_path()
        if path:
            shutil.copy2(path, f"{path}.v2.0-backup-{now():%Y%m%d%H%M%S}")
        with engine.begin() as con:
            con.execute(text("ALTER TABLE loans ADD COLUMN due_at " + ("DATETIME" if path else "TIMESTAMP")))
    Base.metadata.create_all(engine)


def seed() -> None:
    """Same demonstration data as V1, only when the catalogue has no section."""
    with SessionLocal() as db:
        if db.scalar(select(Section.id).limit(1)) is not None:
            return
        rows = [("GEN", "المراجع العامة / Références générales", "Salle principale – rayon A"),
                ("HIS", "التاريخ / Histoire", "Salle principale – rayon B"),
                ("LIT", "الأدب / Littérature", "Salle principale – rayon C"),
                ("CHD", "الأطفال / Jeunesse", "Espace jeunesse"),
                ("SCI", "العلوم / Sciences", "Salle principale – rayon D")]
        sec = {c: Section(code=c, name=n, location=l) for c, n, l in rows}
        db.add_all(sec.values())
        db.flush()
        demo = [("9780000000001", "تاريخ الجزائر", "عينة تجريبية", "تاريخ الجزائر", "ar", "HIS", "all"),
                ("9780000000002", "مدخل إلى الأدب العربي", "عينة تجريبية", "الأدب العربي", "ar", "LIT", "all"),
                ("9780000000003", "Initiation aux sciences", "Exemple de démonstration", "Sciences", "fr", "SCI", "all"),
                ("9780000000004", "قصص للأطفال", "عينة تجريبية", "أدب الطفل", "ar", "CHD", "6-8")]
        for isbn, title, author, subject, lang, code, aud in demo:
            db.add(Book(isbn=isbn, title=title, author=author, subject=subject, language=lang,
                        publisher="بيانات تجريبية" if lang == "ar" else "Données de démonstration",
                        shelf_code=f"{code}-001", section_id=sec[code].id, audience=aud))
        db.commit()
