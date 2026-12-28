"""Second enrichment wave: tourism, university, sports, media, crafts, environment of Saïda."""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import db  # noqa: E402
from sqlalchemy import select  # noqa: E402

CREDIT = "Bibliothèque publique OUANZAR ABDELKRIM de Saïda"

HERITAGE = [
    {
        "title_ar": "جامعة الدكتور مولاي الطاهر بسعيدة",
        "title_fr": "Université Dr Moulay Tahar de Saïda",
        "text_ar": "أُنشئت جامعة الدكتور مولاي الطاهر سنة 1986، وهي من أقدم الجامعات في الجنوب الغربي الجزائري. "
                   "تضم ثماني كليات وتستقبل أكثر من 12 000 طالب، وتسهم في إشعاع مدينة سعيدة العلمي "
                   "والثقافي. يحمل اسم شيخ زاوية مولاي الطيب، تقديراً لدورها التاريخي في التعليم.",
        "text_fr": "Créée en 1986, l'Université Dr Moulay Tahar est l'une des plus anciennes du sud-ouest "
                   "algérien. Ses huit facultés accueillent plus de 12 000 étudiants et irriguent la vie "
                   "intellectuelle de Saïda. Elle porte le nom d'un cheikh de la zaouïa Moulay El Tayeb.",
    },
    {
        "title_ar": "الرياضة في سعيدة",
        "title_fr": "Le sport à Saïda",
        "text_ar": "تُعرف سعيدة بنشاط رياضي متنوع، أبرزه كرة القدم بملعب سعيد عمارة وملعب الأخوين براشي، "
                   "إلى جانب سباقات الخيل المرتبطة بمربط الشوشاوة. تُعدّ الرياضة فضاءً للشباب "
                   "وتُشارك المدينة في البطولات الوطنية الجهوية.",
        "text_fr": "Saïda dispose d'une vie sportive active, notamment le football au stade Saïd Amara et au "
                   "stade des Frères Braci, ainsi que les courses hippiques liées au haras de Chaouchaoua. "
                   "Le sport reste un espace de rassemblement pour la jeunesse de la wilaya.",
    },
    {
        "title_ar": "الإذاعة الجهوية لسعيدة",
        "title_fr": "La radio régionale de Saïda",
        "text_ar": "تبث الإذاعة الجهوية لسعيدة على التردد 101.3 ميغاهرتز، وتُعدّ صوت المنطقة في الإعلام "
                   "المحلي، تنقل الأخبار والثقافة والتراث والبرامج التربوية بالعربية والفرنسية، "
                   "وتواكب الأنشطة الثقافية للمكتبة والجامعة.",
        "text_fr": "La radio régionale de Saïda diffuse sur 101.3 FM. Voix de la wilaya, elle relaie "
                   "l'actualité locale, la culture, le patrimoine et les programmes éducatifs en arabe et en "
                   "français, en accompagnant les activités de la bibliothèque et de l'université.",
    },
    {
        "title_ar": "حيّ ديستريش",
        "title_fr": "Le quartier de Distrish",
        "text_ar": "يُعدّ حيّ ديستريش من الأحياء المعروفة بمدينة سعيدة، ويجمع بين الطابع العمراني الحديث "
                   "والحياة اليومية النابضة للسكان، مع المرافق التجارية والمساجد والمدارس. "
                   "يعكس تطور المدينة وتوسّعها عبر العقود الأخيرة.",
        "text_fr": "Distrish est l'un des quartiers connus de la ville de Saïda, mêlant urbanisme récent et "
                   "vie quotidienne animée, commerces, mosquées et écoles. Il illustre la croissance et "
                   "l'extension de la cité au fil des décennies.",
    },
    {
        "title_ar": "المساجد التراثية بسعيدة",
        "title_fr": "Mosquées et lieux de culte de Saïda",
        "text_ar": "تضم مدينة سعيدة مساجد عريقة من بينها مسجد عبد الرحمن بن عوف، إلى جانب الزوايا "
                   "والمقامات التي تُشكّل نسيجاً روحياً وثقافياً للمدينة. كانت هذه المساجد والزوايا "
                   "مراكز للتعليم والتجمع، ولعبت دوراً في مقاومة الاستعمار.",
        "text_fr": "Saïda compte des mosquées historiques, dont la mosquée Abderrahmane Ibn Aouf, aux côtés "
                   "des zaouïas et sanctuaires qui forment le tissu spirituel de la ville. Lieux d'enseignement "
                   "et de rassemblement, ils jouèrent aussi un rôle dans la résistance.",
    },
    {
        "title_ar": "الساعات الشمسية بسعيدة",
        "title_fr": "Les cadrans solaires de Saïda",
        "text_ar": "تحتفظ سعيدة بعدة ساعات شمسية تاريخية تُعدّ شاهداً على اهتمام المدينة بالعلم والفلك "
                   "والهندسة عبر العصور، وتُثلّم معالم تراثية يمكن للزوار والمهتمين بالتاريخ العلمي "
                   "التعرّف عليها ضمن جولات المدينة.",
        "text_fr": "Saïda conserve plusieurs cadrans solaires historiques, témoins de l'intérêt porté aux "
                   "sciences, à l'astronomie et à l'architecture à travers les époques. Ils constituent un "
                   "patrimoine scientifique méconnu à découvrir lors des visites de la ville.",
    },
    {
        "title_ar": "الفلاحة والتنمية الريفية",
        "title_fr": "Agriculture et développement rural",
        "text_ar": "تُعدّ الفلاحة ركيزة اقتصاد الولاية: الحبوب والكروم والإلف وتربية الماشية، "
                   "مع مشاريع تنمية ريفية واستغلال مياه جوفية. تسهم التعاونيات الفلاحية في توفير "
                   "المنتجات المحلية وتدعم الأمن الغذائي والاقتصاد الريفي.",
        "text_fr": "L'agriculture est un pilier de l'économie de la wilaya : céréales, vigne, alfa et élevage, "
                   "appuyés par des projets de développement rural et l'exploitation des nappes souterraines. "
                   "Les coopératives locales contribuent à l'économie rurale et à la sécurité alimentaire.",
    },
    {
        "title_ar": "الآثار والتماثيل القديمة",
        "title_fr": "Vestiges archéologiques et statuettes",
        "text_ar": "عثر في منطقة سعيدة على تماثيل وقطع أثرية تعود إلى العصور القديمة، منها تماثيل برونزية "
                   "وشواهد على الوجود الروماني (Ad Speluncas). تُذكّر هذه الاكتشافات بعمق التاريخ "
                   "الإنساني للمنطقة الواقعة بين التل والهضاب العليا.",
        "text_fr": "Des statuettes en bronze et des vestiges antiques ont été mis au jour dans la région de "
                   "Saïda, confirmant la présence romaine (Ad Speluncas). Ces découvertes témoignent de la "
                   "profondeur historique de ce territoire de transition entre le Tell et les Hauts-Plateaux.",
    },
]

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
    ah = ab = 0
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
        s.commit()
    print(f"OK: +{ah} patrimoine, +{ab} livres")
    return 0


if __name__ == "__main__":
    sys.exit(main())
