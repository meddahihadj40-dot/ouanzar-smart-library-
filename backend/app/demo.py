"""Demonstration books created by db.seed(), and their removal before entering the real catalogue."""
from __future__ import annotations
from sqlalchemy import delete, select

from . import config
from .db import Book, BookRequest, Loan, SessionLocal

# A book is removed only if ISBN, title and publisher are all still the demonstration ones:
# a demonstration entry that staff turned into a real book is kept.
DEMO = [("9780000000001", "تاريخ الجزائر", "بيانات تجريبية"),
        ("9780000000002", "مدخل إلى الأدب العربي", "بيانات تجريبية"),
        ("9780000000003", "Initiation aux sciences", "Données de démonstration"),
        ("9780000000004", "قصص للأطفال", "بيانات تجريبية")]


def _find(db) -> list[Book]:
    found = (db.scalar(select(Book).where(Book.isbn == i, Book.title == t, Book.publisher == p)) for i, t, p in DEMO)
    return [b for b in found if b]


def titles() -> list[str]:
    with SessionLocal() as db:
        return [b.title for b in _find(db)]


def remove() -> list[str]:
    """Deletes them with their test loans, reservations counts and covers (SQLite may reuse the numbers)."""
    with SessionLocal() as db:
        books = _find(db)
        ids, names = [b.id for b in books], [b.title for b in books]
        if ids:
            db.execute(delete(Loan).where(Loan.book_id.in_(ids)))
            db.execute(delete(BookRequest).where(BookRequest.book_id.in_(ids)))
            for b in books:
                db.delete(b)
            db.commit()
    for i in ids:
        (config.data_dir() / "covers" / f"{i}.jpg").unlink(missing_ok=True)
    return names
