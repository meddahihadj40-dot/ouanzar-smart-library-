"""Repair already-seeded heritage entries in any database (local SQLite or DATABASE_URL)."""
from __future__ import annotations
import sys
from pathlib import Path
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
from app import config, db  # noqa: E402
import seed_saida, seed_enrich, seed_enrich2  # noqa: E402

AR_CREDIT = "مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة"
FR_CREDIT = "Bibliothèque publique OUANZAR ABDELKRIM de Saïda"
DROP = {"Les cadrans solaires de Saïda", "Vestiges archéologiques et statuettes"}


def by_fr(items, title):
    return next(f for f in items if f["title_fr"] == title)


def main() -> int:
    db.init_db()
    fixes = {}
    with db.SessionLocal() as s:
        for x in list(s.scalars(select(db.Heritage))):
            if x.title_fr in DROP:
                (config.data_dir() / "heritage" / f"{x.id}.jpg").unlink(missing_ok=True)
                s.delete(x)
                fixes["deleted"] = fixes.get("deleted", 0) + 1
                continue
            if x.credit == FR_CREDIT:
                x.credit = AR_CREDIT
                fixes["credit"] = fixes.get("credit", 0) + 1
            patch = None
            if "Djebel Onk" in (x.text_fr or "") or "جبل أونك" in (x.text_ar or ""):
                patch = by_fr(seed_saida.FICHES, "Économie et ressources")
            elif x.title_fr == "Daïra d'El Hassasna" and "ثروات معدنية" in (x.text_ar or ""):
                patch = by_fr(seed_enrich.HERITAGE, "Daïra d'El Hassasna")
            elif x.title_fr == "La radio régionale de Saïda" and "101.3" in (x.text_fr or ""):
                patch = by_fr(seed_enrich2.HERITAGE, "La radio régionale de Saïda")
            elif x.title_fr == "Agriculture et développement rural" and ("vigne" in (x.text_fr or "") or "الكروم" in (x.text_ar or "")):
                patch = by_fr(seed_enrich2.HERITAGE, "Agriculture et développement rural")
            if patch:
                x.text_ar, x.text_fr = patch["text_ar"], patch["text_fr"]
                fixes["text"] = fixes.get("text", 0) + 1
        book = next(b for b in seed_saida.BOOKS if b["isbn"] == "SAIDA-20-004")
        for b in s.scalars(select(db.Book).where(db.Book.isbn == "SAIDA-20-004")):
            b.subject, b.keywords = book["subject"], book["keywords"]
            fixes["book"] = fixes.get("book", 0) + 1
        s.commit()
    print("OK:", fixes or "nothing to repair")
    return 0


if __name__ == "__main__":
    sys.exit(main())
