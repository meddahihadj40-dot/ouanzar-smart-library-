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

CREDIT = "Bibliothèque publique OUANZAR ABDELKRIM de Saïda"

HERITAGE = [
    {
        "title_ar": "دائرة سعيدة",
        "title_fr": "Daïra de Saïda",
        "text_ar": "دائرة سعيدة هي الدائرة المركزية لولاية سعيدة، وتضم بلدية سعيدة وحدها. "
                   "تُعدّ المقر الإداري والاقتصادي والجامعي للولاية، وتحتضن مكتبة وانزار عبد الكريم العمومية "
                   "وجامعة الدكتور مولاي الطاهر والمسرح الجهوي. بلغ عدد سكانها حوالي 128 413 نسمة سنة 2008 "
                   "على مساحة تقارب 75,8 كلم².",
        "text_fr": "La daïra de Saïda est la circonscription centrale de la wilaya ; elle ne compte que la commune "
                   "de Saïda. Elle abrite le chef-lieu administratif, économique et universitaire, la bibliothèque "
                   "publique OUANZAR ABDELKRIM, l'Université Dr Moulay Tahar et le théâtre régional. "
                   "Sa population était d'environ 128 413 habitants en 2008 pour ~75,8 km².",
    },
    {
        "title_ar": "دائرة عين الحجر",
        "title_fr": "Daïra d'Aïn El Hadjar",
        "text_ar": "تضم دائرة عين الحجر ثلاث بلديات: عين الحجر، مولاي العربي، وسيدي أحمد. "
                   "تُعرف بتربتها الزراعية الخصبة وبالينابيع والعيون، وبموقعها على الطريق الرابط بين "
                   "الهضاب العليا والشمال الجزائري. بلغ عدد سكانها حوالي 54 680 نسمة سنة 2008.",
        "text_fr": "La daïra d'Aïn El Hadjar regroupe trois communes : Aïn El Hadjar, Moulay Larbi et Sidi Ahmed. "
                   "Elle est connue pour ses terres agricoles, ses sources et sa position sur l'axe reliant "
                   "les Hauts-Plateaux au nord du pays (~54 680 habitants en 2008).",
    },
    {
        "title_ar": "دائرة سيدي بوبكر",
        "title_fr": "Daïra de Sidi Boubekeur",
        "text_ar": "تضم أربع بلديات: سيدي بوبكر، أولاد خالد، سيدي عمار، وحونة. "
                   "تتميز بتراثها الروحي والزاوية والمقامات، وبنشاطها الفلاحي والرعوي. "
                   "بلغ عدد سكانها حوالي 65 437 نسمة سنة 2008، مما يجعلها من أكثر الدوائر اكتظاظاً بعد سعيدة.",
        "text_fr": "La daïra de Sidi Boubekeur compte quatre communes : Sidi Boubekeur, Ouled Khaled, Sidi Amar "
                   "et Hounet. Elle se distingue par son patrimoine spirituel (zaouïas et sanctuaires) et son "
                   "activité agricole et pastorale (~65 437 habitants en 2008).",
    },
    {
        "title_ar": "دائرة الحساسنة",
        "title_fr": "Daïra d'El Hassasna",
        "text_ar": "تضم ثلاث بلديات: الحساسنة، عين السخونة، والمعمرة. "
                   "تقع في الجنوب الشرقي للولاية وتتميز بمناخ شبه جاف وبغطاء نباتي من الإلف والشيح، "
                   "وبثروات معدنية ومحاجر. بلغ عدد سكانها حوالي 27 505 نسمة سنة 2008.",
        "text_fr": "La daïra d'El Hassasna réunit trois communes : El Hassasna, Aïn Sekhouna et Maamora. "
                   "Située au sud-est de la wilaya, elle est marquée par le climat semi-aride, la steppe à alfa "
                   "et les carrières (~27 505 habitants en 2008).",
    },
    {
        "title_ar": "دائرة أولاد إبراهيم",
        "title_fr": "Daïra d'Ouled Brahim",
        "text_ar": "تضم ثلاث بلديات: أولاد إبراهيم، تيرسين، وعين سلطان. "
                   "شهدت هذه المنطقة معركة جبل الأخضر في 19 ديسمبر 1958، وهي من أبرز محطات حرب التحرير "
                   "في ولاية V التاريخية. بلغ عدد سكانها حوالي 3 408 نسمة سنة 2008.",
        "text_fr": "La daïra d'Ouled Brahim comprend trois communes : Ouled Brahim, Tircine et Aïn Soltane. "
                   "Elle fut le théâtre de la bataille du Djebel El Akhdar (19 décembre 1958), un haut fait de "
                   "la wilaya V historique (~3 408 habitants en 2008).",
    },
    {
        "title_ar": "دائرة يوب",
        "title_fr": "Daïra de Youb",
        "text_ar": "تضم بلديتي يوب ودوي ثابت، وتقع في أقصى جنوب غرب الولاية. "
                   "تُعرف بطبيعتها السهبية وبالتربية التقليدية وبالتراث المحلي. "
                   "بلغ عدد سكانها حوالي 7 164 نسمة سنة 2008.",
        "text_fr": "La daïra de Youb regroupe les communes de Youb et Doui Thabet, à l'extrême sud-ouest de la "
                   "wilaya. Elle est connue pour sa steppe, l'élevage traditionnel et son patrimoine local "
                   "(~7 164 habitants en 2008).",
    },
    {
        "title_ar": "الأستاذ عبد الكريم وانزار",
        "title_fr": "Le professeur Abdelkrim Ouanzar",
        "text_ar": "يحمل اسمه الأستاذ عبد الكريم وانزار، المربي المتفاني الذي خدم التربية والتعليم في ولاية سعيدة. "
                   "عُرف بصرامته واجتهاده وحرصه على غرس الانضباط وحب المعرفة والعمل لدى الأجيال، "
                   "وقد أُطلق اسمه على المكتبة العمومية الرئيسية لولاية سعيدة تقديراً لعطائه.",
        "text_fr": "La bibliothèque porte le nom du regretté professeur Abdelkrim Ouanzar, éducateur dévoué de "
                   "la wilaya de Saïda, connu pour sa rigueur, son sérieux et son amour du savoir. Son nom a été "
                   "donné à la bibliothèque principale de lecture publique en reconnaissance de son engagement "
                   "au service de l'éducation et de la culture.",
    },
    {
        "title_ar": "زاوية مولاي الطيب",
        "title_fr": "La zaouïa Moulay El Tayeb",
        "text_ar": "تُعدّ زاوية مولاي الطيب بسعيدة من الزوايا العلمية العريقة التي أسهمت في تعليم الفقه والقرآن "
                   "وتخريج العلماء والأئمة منذ أواخر القرن التاسع عشر. بنيت بفضل مبادرة أبناء المنطقة "
                   "والمحسنين، وكانت مركز عبور وتجمع للمجاهدين إبان الثورة التحريرية. "
                   "ارتبط اسمها بجامعة الدكتور مولاي الطاهر التي تحمل اسم أحد شيوخها.",
        "text_fr": "La zaouïa Moulay El Tayeb de Saïda est une institution spirituelle et savante fondée à la fin "
                   "du XIXe siècle grâce à la générosité des habitants. Elle a formé juristes et imams, servit de "
                   "point de ralliement aux moudjahidine pendant la guerre de libération, et a donné son nom à "
                   "l'Université Dr Moulay Tahar.",
    },
    {
        "title_ar": "معركة جبل الأخضر",
        "title_fr": "La bataille du Djebel El Akhdar",
        "text_ar": "وقعت معركة جبل الأخضر في 19 ديسمبر 1958 ببلدية أولاد إبراهيم (ولاية سعيدة)، "
                   "وتُعدّ من المعارك الحاسمة في مسار حرب التحرير ضمن wilaya V التاريخية (المنطقة السادسة). "
                   "تُخلّد ذكراها إلى جانب معارك جبل بواتروس، الخليفة، ميمونة، تامسنا وحاسي البيض.",
        "text_fr": "La bataille du Djebel El Akhdar se déroula le 19 décembre 1958 dans la commune d'Ouled Brahim "
                   "(wilaya de Saïda). Elle compte parmi les combats décisifs de la wilaya V historique (6e région), "
                   "aux côtés de Djebel Bouatrous, El Khalifa, Maymouna, Tamesna et Hassi Labiad.",
    },
    {
        "title_ar": "مربط خيول الشوشاوة",
        "title_fr": "Le haras de Chaouchaoua",
        "text_ar": "يُعدّ مربط الشوشاوة بسعيدة من أقدم مرابط الخيول في الجزائر، وقد أسسه الاستعمار سنة 1844 "
                   "لتربية الخيول العربية والبربرية وخيول السباق. بعد الاستقلال واصل دوره في الحفاظ على "
                   "السلالات الأصيلة وتنظيم سباقات الخيل، وهو معلمة اقتصادية ورياضية وسياحية للولاية.",
        "text_fr": "Le haras de Chaouchaoua à Saïda, fondé en 1844, est l'un des plus anciens haras d'Algérie. "
                   "Consacré à l'élevage des chevaux arabes, barbes et de course, il préserve les races locales "
                   "et anime la vie sportive et touristique de la wilaya.",
    },
    {
        "title_ar": "المسرح الجهوي بسعيدة",
        "title_fr": "Le théâtre régional de Saïda",
        "text_ar": "بُني المسرح الجهوي بسعيدة سنة 1912، وهو من أقدم المسارح في المنطقة الغربية. "
                   "بعد الاستقلال تولّت بلدية سعيدة إدارته حتى سنة 2011، ولا يزال منصة للإبداع المسرحي "
                   "والأنشطة الثقافية والفنية التي تُنشّط الحياة اليومية للمدينة.",
        "text_fr": "Construit en 1912, le théâtre régional de Saïda est l'un des plus anciens de l'ouest algérien. "
                   "Géré par la commune après l'indépendance jusqu'en 2011, il demeure un lieu vivant de création "
                   "théâtrale et d'animation culturelle.",
    },
]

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
    ah = ab = aa = an = aset = 0
    today = date.today()
    with db.SessionLocal() as s:
        for f in HERITAGE:
            if not s.scalar(select(db.Heritage.id).where(db.Heritage.title_fr == f["title_fr"])):
                s.add(db.Heritage(**{**f, "credit": CREDIT}))
                ah += 1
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
    print(f"OK: +{ah} patrimoine, +{ab} livres, +{aa} activites, +{an} annonces, +{aset} reglages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
