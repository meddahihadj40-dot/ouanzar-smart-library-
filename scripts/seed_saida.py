"""Seed catalogue entries about the wilaya of Saïda.

Idempotent: existing entries (by title_fr / title_ar / isbn) are left untouched.
Usage: python scripts/seed_saida.py
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import config, db  # noqa: E402
from sqlalchemy import select  # noqa: E402

BOOKS = [
    {
        "title": "Wilaya de Saïda : monographie et présentation générale",
        "author": "Direction générale des collectivités locales",
        "isbn": "SAIDA-20-001",
        "subject": "Wilaya de Saïda — Géographie, population, administration",
        "language": "fr",
        "publisher": "Ministère de l'Intérieur",
        "publication_year": 2020,
        "shelf_code": "SAID-001",
        "availability": "Disponible",
        "section_code": "SAID",
        "keywords": "saïda, wilaya 20, hauts plateaux, daïras, communes, algérie",
        "audience": "all",
    },
    {
        "title": "ولاية سعيدة: التاريخ والمقاومة",
        "author": "أرشيف الولاية",
        "isbn": "SAIDA-20-002",
        "subject": "تاريخ سعيدة، حرب التحرير، معركة جبل الأخضر",
        "language": "ar",
        "publisher": "مكتبة سعيدة العمومية",
        "shelf_code": "SAID-002",
        "availability": "Disponible",
        "section_code": "SAID",
        "keywords": "سعيدة، التاريخ، المقاومة، جبل الأخضر، ولاية V",
        "audience": "all",
    },
    {
        "title": "Patrimoine culturel et sites de Saïda",
        "author": "Direction du tourisme et de l'artisanat de Saïda",
        "isbn": "SAIDA-20-003",
        "subject": "Patrimoine, théâtre régional 1912, kouba Sidi Abdelkader, Chaouchaoua",
        "language": "fr",
        "publisher": "Direction du Tourisme de Saïda",
        "shelf_code": "SAID-003",
        "availability": "Disponible",
        "section_code": "SAID",
        "keywords": "saïda, patrimoine, tourisme, théâtre, marabout, haras",
        "audience": "all",
    },
    {
        "title": "Économie et ressources naturelles de la wilaya de Saïda",
        "author": "Agence de développement rural",
        "isbn": "SAIDA-20-004",
        "subject": "Agriculture, matériaux de construction, élevage équin, Chaouchaoua",
        "language": "fr",
        "publisher": "Wilaya de Saïda",
        "shelf_code": "SAID-004",
        "availability": "Disponible",
        "section_code": "SAID",
        "keywords": "saïda, économie, ciment, chaux, granulats, chevaux, chaouchaoua",
        "audience": "adult",
    },
    {
        "title": "حكايات من سعيدة للصغار",
        "author": "جمعية أصدقاء المكتبة",
        "isbn": "SAIDA-20-005",
        "subject": "قصص أطفال مستوحاة من تراث ومدينة سعيدة",
        "language": "ar",
        "publisher": "مكتبة سعيدة العمومية",
        "shelf_code": "SAID-005",
        "availability": "Disponible",
        "section_code": "SAID",
        "keywords": "سعيدة، أطفال، حكايات، تراث",
        "audience": "6-8",
    },
]


def main() -> int:
    db.init_db()
    added_b = 0
    with db.SessionLocal() as s:
        sa = s.scalar(select(db.Section).where(db.Section.code == "SAID"))
        if not sa:
            sa = db.Section(code="SAID", name="السعيد / Saïda — Patrimoine local",
                            location="Espace Saïda – rayon local")
            s.add(sa)
            s.flush()
        for b in BOOKS:
            row = s.scalar(select(db.Book).where(db.Book.isbn == b["isbn"]))
            if not row:
                data = {k: v for k, v in b.items() if k != "section_code"}
                s.add(db.Book(**data, section_id=sa.id))
                added_b += 1
            elif "Djebel Onk" in (row.subject or "") or "djebel onk" in (row.keywords or ""):
                row.subject, row.keywords = b["subject"], b["keywords"]
                fixed_b += 1
        s.commit()
    print(f"OK: {added_b} fiches catalogue ajoutées (total {len(BOOKS)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
