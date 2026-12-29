"""Enrich the OUANZAR Saïda library: daïras, figures, selections, authors, activities, settings.

Idempotent: skips existing entries by their unique title / key / isbn.
Usage: python scripts/seed_enrich.py
"""
from __future__ import annotations
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import db  # noqa: E402
from sqlalchemy import select  # noqa: E402

BOOKS = [
    {"title": "Les daïras de la wilaya de Saïda : guides et monographies", "author": "Collectif local",
     "isbn": "SAIDA-20-101", "subject": "Daïras, communes, territoire", "language": "fr",
     "publisher": "Bibliothèque OUANZAR ABDELKRIM", "shelf_code": "SAID-101", "availability": "Disponible",
     "section_code": "SAID", "keywords": "saïda, daïras, communes, aïn el hadjar, youb, ouled brahim", "audience": "all"},
    {"title": "سيرة الأستاذ عبد الكريم وانزار", "author": "جمعية أصدقاء المكتبة",
     "isbn": "SAIDA-20-102", "subject": "الأستاذ عبد الكريم وانزار، التربية في سعيدة", "language": "ar",
     "publisher": "مكتبة سعيدة العمومية", "shelf_code": "SAID-102", "availability": "Disponible",
     "section_code": "SAID", "keywords": "وانزار، عبد الكريم، سعيدة، التربية", "audience": "all"},
    {"title": "مربط الشوشاوة وتاريخ الخيل بسعيدة", "author": "المصلحة المحلية للتراث",
     "isbn": "SAIDA-20-103", "subject": "الخيل، الشوشاوة، التراث الاقتصادي", "language": "ar",
     "publisher": "مكتبة سعيدة العمومية", "shelf_code": "SAID-103", "availability": "Disponible",
     "section_code": "SAID", "keywords": "الشوشاوة، الخيل، سعيدة، تراث", "audience": "all"},
    {"title": "Anthologie des écrivains algériens", "author": "Collectif",
     "isbn": "DZ-LIT-201", "subject": "Littérature algérienne, auteurs, anthologie", "language": "fr",
     "publisher": "Éditions nationales", "shelf_code": "LIT-201", "availability": "Disponible",
     "section_code": "LIT", "keywords": "algérie, littérature, auteurs, anthologie", "audience": "adult"},
    {"title": "مختارات من الأدب الجزائري", "author": "هيئة تحرير أدبية",
     "isbn": "DZ-LIT-202", "subject": "الأدب الجزائري، الشعر، الرواية", "language": "ar",
     "publisher": "دار النشر الوطنية", "shelf_code": "LIT-202", "availability": "Disponible",
     "section_code": "LIT", "keywords": "الأدب الجزائري، الشعر، الرواية", "audience": "adult"},
    {"title": "Histoire de l'Algérie : des origines à l'indépendance", "author": "Collectif d'historiens",
     "isbn": "DZ-HIS-301", "subject": "Histoire de l'Algérie, résistance, libération", "language": "fr",
     "publisher": "Éditions universitaires", "shelf_code": "HIS-301", "availability": "Disponible",
     "section_code": "HIS", "keywords": "algérie, histoire, résistance, indépendance", "audience": "12-15"},
    {"title": "تاريخ الجزائر من الفتح إلى الاستقلال", "author": "أساتذة التاريخ",
     "isbn": "DZ-HIS-302", "subject": "تاريخ الجزائر، المقاومة، الاستقلال", "language": "ar",
     "publisher": "دار المعرفة", "shelf_code": "HIS-302", "availability": "Disponible",
     "section_code": "HIS", "keywords": "تاريخ الجزائر، المقاومة، الاستقلال", "audience": "12-15"},
    {"title": "Le livre du mois : Trésors du patrimoine de Saïda", "author": "Bibliothèque OUANZAR ABDELKRIM",
     "isbn": "SAIDA-20-104", "subject": "Sélection du mois, patrimoine, culture", "language": "fr",
     "publisher": "Bibliothèque OUANZAR ABDELKRIM", "shelf_code": "SAID-104", "availability": "Disponible",
     "section_code": "SAID", "keywords": "livre du mois, sélection, patrimoine, saïda", "audience": "all"},
    {"title": "كتاب الشهر: حكايات من ذاكرة سعيدة", "author": "مكتبة وانزار عبد الكريم",
     "isbn": "SAIDA-20-105", "subject": "كتاب الشهر، ذاكرة سعيدة، قصص", "language": "ar",
     "publisher": "مكتبة سعيدة العمومية", "shelf_code": "SAID-105", "availability": "Disponible",
     "section_code": "SAID", "keywords": "كتاب الشهر، سعيدة، حكايات، ذاكرة", "audience": "all"},
]

ACTIVITIES = [
    ("لقاء أدبي: الأستاذ عبد الكريم وانزار", "Rencontre littéraire : Abdelkrim Ouanzar", 5, "10:00", 40),
    ("ورشة قراءة للأطفال", "Atelier de lecture pour enfants", 9, "14:30", 25),
    ("معرض تراث ولاية سعيدة", "Exposition du patrimoine de Saïda", 14, "09:30", 60),
    ("مسابقة الكتاب الشهر", "Concours du livre du mois", 20, "11:00", 30),
    ("ساعة الحكاية للأطفال", "L'heure du conte pour les enfants", 25, "15:00", 20),
]

SETTINGS = {
    "library_name": "Bibliothèque publique OUANZAR ABDELKRIM de Saïda",
    "address": "Cité Administrative, wilaya de Saïda (20), Algérie",
    "opening_hours": "Dimanche – Jeudi : 08h30 – 16h30",
    "phone": "048 51 25 50",
    "services": "Consultation, recherche documentaire, prêt, activités culturelles, coin jeunesse, accès numérique",
}

ANNOUNCEMENTS = [
    ("مرحباً بكم في مكتبة وانزار عبد الكريم بسعيدة", "Bienvenue à la bibliothèque OUANZAR ABDELKRIM de Saïda"),
    ("كتاب الشهر: تراث سعيدة", "Livre du mois : le patrimoine de Saïda"),
]


def main() -> int:
    db.init_db()
    ab = aa = an = aset = 0
    today = date.today()
    with db.SessionLocal() as s:
        for b in BOOKS:
            if not s.scalar(select(db.Book.id).where(db.Book.isbn == b["isbn"])):
                sec = s.scalar(select(db.Section).where(db.Section.code == b["section_code"]))
                data = {k: v for k, v in b.items() if k != "section_code"}
                s.add(db.Book(**data, section_id=sec.id if sec else None))
                ab += 1
        for ar, fr, offset, time, cap in ACTIVITIES:
            day = today + timedelta(days=offset)
            if not s.scalar(select(db.Activity.id).where(db.Activity.title_fr == fr, db.Activity.day == day)):
                s.add(db.Activity(title_ar=ar, title_fr=fr, day=day, time=time, capacity=cap))
                aa += 1
        for ar, fr in ANNOUNCEMENTS:
            if not s.scalar(select(db.Announcement.id).where(db.Announcement.title_fr == fr)):
                s.add(db.Announcement(title_ar=ar, title_fr=fr, active=True))
                an += 1
        for k, v in SETTINGS.items():
            row = s.get(db.Setting, k)
            if not row:
                s.add(db.Setting(key=k, value=v))
                aset += 1
        s.commit()
    print(f"OK: +{ab} livres, +{aa} activites, +{an} annonces, +{aset} reglages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
