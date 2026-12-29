"""Second enrichment wave: tourism, university, sports, media, crafts, environment of Saïda."""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import db  # noqa: E402
from sqlalchemy import select  # noqa: E402

BOOKS = [
    {"title": "Guide touristique de la wilaya de Saïda", "author": "Direction du tourisme",
     "isbn": "SAIDA-20-201", "subject": "Tourisme, sites, patrimoine, daïras", "language": "fr",
     "publisher": "Wilaya de Saïda", "shelf_code": "SAID-201", "availability": "Disponible",
     "section_code": "SAID", "keywords": "saïda, tourisme, guide, sites, nature", "audience": "all"},
    {"title": "دليل سياحة ولاية سعيدة", "author": "مديرية السياحة",
     "isbn": "SAIDA-20-202", "subject": "السياحة، المعالم، التراث", "language": "ar",
     "publisher": "ولاية سعيدة", "shelf_code": "SAID-202", "availability": "Disponible",
     "section_code": "SAID", "keywords": "سعيدة، سياحة، معالم، تراث", "audience": "all"},
    {"title": "الزراعة والبيئة في الهضاب العليا", "author": "خبراء تنمية ريفية",
     "isbn": "DZ-SCI-401", "subject": "الفلاحة، الإلف، البيئة، المياه", "language": "ar",
     "publisher": "دار العلوم", "shelf_code": "SCI-401", "availability": "Disponible",
     "section_code": "SCI", "keywords": "فلاحة، بيئة، المياه، الهضاب العليا", "audience": "adult"},
    {"title": "Atlas de l'Algérie : régions, reliefs, climat", "author": "Collectif de géographes",
     "isbn": "DZ-SCI-402", "subject": "Géographie de l'Algérie, Hauts-Plateaux, climat", "language": "fr",
     "publisher": "Éditions géographiques", "shelf_code": "SCI-402", "availability": "Disponible",
     "section_code": "SCI", "keywords": "algérie, géographie, climat, hauts plateaux", "audience": "12-15"},
    {"title": "Contes et légendes d'Algérie", "author": "Collectif",
     "isbn": "DZ-CHD-501", "subject": "Contes, légendes, folklore algérien", "language": "fr",
     "publisher": "Éditions jeunesse", "shelf_code": "CHD-501", "availability": "Disponible",
     "section_code": "CHD", "keywords": "contes, légendes, algérie, jeunesse", "audience": "9-11"},
    {"title": "حكايات جدتي الجزائرية", "author": "أدب الطفل",
     "isbn": "DZ-CHD-502", "subject": "قصص شعبية، تراث، أطفال", "language": "ar",
     "publisher": "دار الصغير", "shelf_code": "CHD-502", "availability": "Disponible",
     "section_code": "CHD", "keywords": "حكايات، أطفال، تراث جزائري", "audience": "6-8"},
    {"title": "Les grands écrivains d'Algérie", "author": "Collectif littéraire",
     "isbn": "DZ-LIT-203", "subject": "Kateb Yacine, Mouloud Mammeri, Assia Djebar, Tahar Ouettar",
     "language": "fr", "publisher": "Éditions nationales", "shelf_code": "LIT-203", "availability": "Disponible",
     "section_code": "LIT", "keywords": "algérie, écrivains, littérature, kateb yacine", "audience": "adult"},
]


def main() -> int:
    db.init_db()
    ab = 0
    with db.SessionLocal() as s:
        for b in BOOKS:
            if not s.scalar(select(db.Book.id).where(db.Book.isbn == b["isbn"])):
                sec = s.scalar(select(db.Section).where(db.Section.code == b["section_code"]))
                data = {k: v for k, v in b.items() if k != "section_code"}
                s.add(db.Book(**data, section_id=sec.id if sec else None))
                ab += 1
        s.commit()
    print(f"OK: +{ab} livres")
    return 0


if __name__ == "__main__":
    sys.exit(main())
