"""Content-based recommendations with explanations."""
from __future__ import annotations
from sqlalchemy import select
from . import catalog
from .db import Book, Loan, Reader, SessionLocal
from .text import tokens

REASONS = {
    "ar": {"section": "من نفس القسم", "author": "لنفس المؤلف", "topic": "مواضيع مشتركة: {}", "lang": "باللغة التي اخترتها", "interest": "يطابق اهتمامك: {}", "age": "مناسب لفئتك العمرية", "history": "قريب من إعاراتك السابقة", "chosen": "من القسم الذي اخترته"},
    "fr": {"section": "même section", "author": "même auteur", "topic": "sujets communs : {}", "lang": "dans la langue choisie", "interest": "correspond à votre intérêt : {}", "age": "adapté à la tranche d'âge", "history": "proche de vos emprunts précédents", "chosen": "dans le rayon choisi"},
    "en": {"section": "same section", "author": "same author", "topic": "shared topics: {}", "lang": "in your chosen language", "interest": "matches your interest: {}", "age": "suits the age group", "history": "close to your earlier loans", "chosen": "from the section you chose"},
}


def _topics(b: Book) -> set[str]:
    return set(tokens(f"{b.subject} {b.keywords} {b.title}"))


def _score(b: Book, seed: Book, R: dict) -> tuple[float, list[str]]:
    s, why = 0.0, []
    common = _topics(b) & _topics(seed)
    if common:
        s += 3 * len(common); why.append(R["topic"].format("، ".join(sorted(common)[:3])))
    if b.author == seed.author and seed.author not in ("Auteur inconnu", "عينة تجريبية"):
        s += 4; why.append(R["author"])
    if b.section_id and b.section_id == seed.section_id:
        s += 2; why.append(R["section"])
    return s, why


def similar(book_id: int, lang: str = "ar", limit: int = 5) -> list[dict]:
    R = REASONS.get(lang, REASONS["ar"])
    books = catalog.all_books()
    seed = next((b for b in books if b.id == book_id), None)
    if not seed:
        return []
    out = []
    for b in books:
        if b.id != book_id:
            s, why = _score(b, seed, R)
            if s:
                out.append((s, b, why))
    out.sort(key=lambda x: (-x[0], x[1].title))
    return [{**catalog.book_dict(b), "why": why} for _, b, why in out[:limit]]


def suggest(interests: list[str] | None = None, language: str | None = None, age: str | None = None,
            card_code: str | None = None, lang: str = "ar", limit: int = 5,
            section: str | None = None) -> list[dict]:
    """card_code must come from an authenticated reader token, never from free input."""
    R = REASONS.get(lang, REASONS["ar"])
    books = catalog.all_books()
    history: list[Book] = []
    if card_code:
        with SessionLocal() as db:
            r = db.scalar(select(Reader).where(Reader.card_code == card_code))
            if r and r.history_consent:
                ids = {l.book_id for l in db.scalars(select(Loan).where(Loan.reader_id == r.id))}
                history = [b for b in books if b.id in ids]
    seen = {b.id for b in history}
    out = []
    for b in books:
        if b.id in seen:
            continue
        if age and not (b.audience == age or (b.audience == "all" and b.section and b.section.code == "CHD")):
            continue
        if section and not (b.section and b.section.code.lower() == section.lower()):
            continue
        s, why = 0.0, []
        if section:
            s += 1; why.append(R["chosen"])
        for i in interests or []:
            v = catalog.score(b, i)
            if v:
                s += v; why.append(R["interest"].format(i))
        if history:
            h = max(_score(b, old, R)[0] for old in history)
            if h:
                s += h; why.append(R["history"])
        if age:
            s += 1; why.append(R["age"])
        if (interests or history) and not s:
            continue
        if language and b.language == language:
            s += 1; why.append(R["lang"])
        if s:
            out.append((s, b, why))
    out.sort(key=lambda x: (-x[0], x[1].title))
    return [{**catalog.book_dict(b), "why": why} for _, b, why in out[:limit]]


def reading_path(topic: str, lang: str = "ar") -> list[dict]:
    """Ordered from youngest audience to adult among books matching the topic."""
    order = {"6-8": 0, "9-11": 1, "12-15": 2, "all": 3, "adult": 4}
    found = catalog.search(topic, 50)
    R = REASONS.get(lang, REASONS["ar"])
    found.sort(key=lambda b: order.get(b["audience"], 3))
    return [{**b, "step": i + 1, "why": [R["interest"].format(topic)]} for i, b in enumerate(found[:8])]


def collections() -> list[dict]:
    """Educational collections = one per section."""
    books = catalog.all_books()
    return [{"code": s["code"], "name": s["name"],
             "books": [catalog.book_dict(b) for b in books if b.section_id == s["id"]][:20]}
            for s in catalog.sections()]
