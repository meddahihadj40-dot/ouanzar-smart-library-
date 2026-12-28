"""Local catalogue search (offline) with Arabic-aware ranking."""
from __future__ import annotations
from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload
from .db import Book, BookRequest, Section, SessionLocal
from .text import normalize, tokens

# Small cross-language topic table so that "history" finds "تاريخ".
TOPICS = [
    ["تاريخ", "histoire", "history"], ["ادب", "litterature", "literature"],
    ["علوم", "science", "sciences"], ["اطفال", "طفل", "jeunesse", "enfant", "children", "kids"],
    ["قصه", "قصص", "conte", "story", "stories"], ["جزاير", "algerie", "algeria"],
    ["ذكاء", "intelligence"], ["اصطناعي", "artificielle", "artificial"],
    ["روبوت", "robot", "robotique", "robotics"], ["شعر", "poesie", "poetry"], ["عربي", "arabe", "arabic"],
]


def _syn() -> dict[str, set[str]]:
    table: dict[str, set[str]] = {}
    for group in TOPICS:
        g = {t for w in group for t in (tokens(w) or [normalize(w)])}
        for t in g:
            table.setdefault(t, set()).update(g)
    return table


SYN = _syn()


def book_dict(b: Book) -> dict:
    return {"id": str(b.id), "isbn": b.isbn, "title": b.title, "author": b.author, "subject": b.subject,
            "language": b.language, "publisher": b.publisher, "publication_year": b.publication_year,
            "shelf_code": b.shelf_code, "availability": b.availability,
            "section_code": b.section.code if b.section else None,
            "section_name": b.section.name if b.section else None,
            "keywords": b.keywords, "audience": b.audience}


def all_books() -> list[Book]:
    with SessionLocal() as db:
        return list(db.scalars(select(Book).options(joinedload(Book.section)).order_by(Book.title)))


def score(b: Book, query: str) -> float:
    nq = normalize(query)
    if not nq:
        return 1.0
    total = 0.0
    fields = [(b.title, 5), (b.subject, 3), (b.keywords, 3), (b.author, 3),
              (b.section.name if b.section else "", 1)]
    for value, weight in fields:
        nv = normalize(value or "")
        vt = set(tokens(value or ""))
        if nq in nv:
            total += weight * 3
        for t in tokens(query):
            if t in vt:
                total += weight
            elif SYN.get(t, set()) & vt:
                total += weight * 0.6
            elif len(t) >= 4 and any(v.startswith(t) for v in vt):
                total += weight * 0.5
    if query.strip() in (b.isbn or "", b.shelf_code or "") or (len(nq) > 3 and nq in normalize(f"{b.isbn or ''} {b.shelf_code}")):
        total += 20
    return total


def search(query: str, limit: int = 20, audience: str | None = None) -> list[dict]:
    """V1 semantics (empty query lists everything) plus normalised, ranked matching."""
    books = all_books()
    if audience:
        books = [b for b in books if b.audience == audience or (b.section and b.section.code == "CHD")]
    if query.strip() and not tokens(query) and not any(ch.isdigit() for ch in query):
        return []
    ranked = [(score(b, query), b) for b in books]
    wanted = len(tokens(query))
    ranked = [(s, b) for s, b in ranked if s > (1.0 if wanted > 1 else 0)]
    ranked.sort(key=lambda x: (-x[0], x[1].title))
    return [book_dict(b) for _, b in ranked[:limit]]


def get_book(book_id: int) -> dict | None:
    with SessionLocal() as db:
        b = db.get(Book, book_id)
        return book_dict(b) if b else None


def location(book_id: int) -> dict | None:
    with SessionLocal() as db:
        b = db.get(Book, book_id)
        if not b:
            return None
        db.add(BookRequest(book_id=b.id))
        db.commit()
        return {"book_id": str(b.id), "title": b.title,
                "section": b.section.name if b.section else "Non classé",
                "section_code": b.section.code if b.section else None,
                "location": b.section.location if b.section else "Emplacement à vérifier",
                "shelf_code": b.shelf_code, "availability": b.availability,
                "note": "La disponibilité et l'emplacement doivent être confirmés sur place."}


def sections() -> list[dict]:
    with SessionLocal() as db:
        return [{"id": x.id, "code": x.code, "name": x.name, "location": x.location}
                for x in db.scalars(select(Section).order_by(Section.name))]


def find_section(value: str) -> Section | None:
    with SessionLocal() as db:
        s = db.scalar(select(Section).where(or_(Section.code.ilike(value), Section.name.ilike(value))))
        if s:
            return s
        t = set(tokens(value))
        for s in db.scalars(select(Section)):
            names = set(tokens(s.name))
            if t & names or any(SYN.get(x, set()) & names for x in t):
                return s
    return None


def get_book_full(book_id: int) -> dict | None:
    """Like get_book, safe to call after the session is closed (section is loaded)."""
    with SessionLocal() as db:
        b = db.get(Book, book_id, options=[joinedload(Book.section)])
        return book_dict(b) if b else None
