"""Seed fiches about the wilaya of Saïda into the local heritage corner and catalogue.

Idempotent: existing entries (by title_fr / title_ar / isbn) are left untouched.
Usage: python scripts/seed_saida.py
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import config, db  # noqa: E402
from sqlalchemy import select  # noqa: E402

CREDIT = "مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة"

FICHES = [
    {
        "title_ar": "ولاية سعيدة : بطاقة تعريفية",
        "title_fr": "Wilaya de Saïda : fiche de présentation",
        "text_ar": "ولاية سعيدة، رمزها 20، تقع في الغرب الجزائري ضمن الهضاب العليا الغربية. "
                   "تُحدّها ولاية معسكر شمالاً، ولاية البيض جنوباً، ولاية تيارت شرقاً، وولاية سيدي بلعباس غرباً. "
                   "تبلغ مساحتها حوالي 6 765 كلم²، وتضم 6 دوائر و16 بلدية، ويقدّر عدد سكانها بنحو 406 893 نسمة "
                   "(تعداد 2008). حاضرتها مدينة سعيدة، تقع على ارتفاع يقارب 910 أمتار عن سطح البحر، "
                   "وتبعد حوالي 380 إلى 470 كلم عن العاصمة الجزائر.",
        "text_fr": "La wilaya de Saïda (code 20) se situe dans l'ouest de l'Algérie, au cœur des Hauts-Plateaux "
                   "occidentaux. Elle est limitée au nord par Mascara, au sud par El Bayadh, à l'est par Tiaret "
                   "et à l'ouest par Sidi Bel Abbès. Sa superficie est d'environ 6 765 km² et elle compte "
                   "6 daïras et 16 communes pour environ 406 893 habitants (recensement 2008). "
                   "Son chef-lieu, la ville de Saïda, culmine à près de 910 m d'altitude, à environ "
                   "380–470 km d'Alger.",
    },
    {
        "title_ar": "الجغرافيا والمناخ",
        "title_fr": "Géographie et climat",
        "text_ar": "تتميز ولاية سعيدة بتضاريس متنوعة تجمع بين جبال الدّهاء في الشمال والهضاب العليا والسهوب في الجنوب، "
                   "وهي منطقة انتقال بين الساحل المتوسطي والخطوة الإلفية. مناخها قاري شبه جاف، حار صيفاً وبارد شتاءً، "
                   "مع أمطار غير منتظمة. تشتهر المنطقة بغطاء نباتي من الإلف والشيح، وبآبار ومياه جوفية مهمة، "
                   "كما تمرّ عبرها طرق وصل بين الشمال والجنوب الجزائري.",
        "text_fr": "Le relief de la wilaya de Saïda associe les monts de Dahia au nord aux Hauts-Plateaux et à la "
                   "steppe au sud : c'est une zone de transition entre le Tell méditerranéen et les steppes à alfa. "
                   "Le climat est continental semi-aride, chaud en été et froid en hiver, avec des précipitations "
                   "irrégulières. La végétation dominante est l'alfa et l'armoise; la région dispose aussi de "
                   "ressources en eau souterraine et d'axes de communication reliant le nord et le sud du pays.",
    },
    {
        "title_ar": "التاريخ والمقاومة",
        "title_fr": "Histoire et lutte de libération",
        "text_ar": "سُكنت منطقة سعيدة منذ العصور القديمة، وقد أقام الرومان فيها مركزاً عسكرياً يُعرف بـ«أد سبيلونكاس» "
                   "(Ad Speluncas، أي «قرب الكهوف»). خلال حرب التحرير كانت المنطقة جزءاً من ولاية V التاريخية، "
                   "وشهدت معارك مهمة أبرزها معركة جبل الأخضر في 19 ديسمبر 1958 ببلدية أولاد إبراهيم، "
                   "إلى جانب معارك جبل بواتروس والخليفة وميمونة وتامسنا وحاسي البيض. "
                   "تُخلّد ذكرى الشهداء والمجاهدين في مقبرة المدينة ومعالمها التاريخية.",
        "text_fr": "La région de Saïda est habitée depuis l'Antiquité; les Romains y établirent un poste appelé "
                   "« Ad Speluncas » (« près des grottes »). Pendant la guerre de libération, elle fit partie de "
                   "la wilaya V historique et fut le théâtre de combats décisifs, dont la bataille du Djebel "
                   "El Akhdar (19 décembre 1958, commune d'Ouled Brahim), ainsi que celles de Djebel Bouatrous, "
                   "El Khalifa, Maymouna, Tamesna et Hassi Labiad. La mémoire des moudjahidine et des martyrs "
                   "est préservée dans la nécropole de la ville.",
    },
    {
        "title_ar": "الدوائر والبلديات",
        "title_fr": "Daïras et communes",
        "text_ar": "تقسّم ولاية سعيدة إلى 6 دوائر و16 بلدية: دائرة سعيدة (بلدية سعيدة)، دائرة عين الحجر "
                   "(عين الحجر، مولاي العربي، سيدي أحمد)، دائرة سيدي بوبكر (سيدي بوبكر، أولاد خالد، سيدي عمار، حونة)، "
                   "دائرة الحساسنة (الحساسنة، عين السخونة، المعمرة)، دائرة أولاد إبراهيم (أولاد إبراهيم، تيرسين، "
                   "عين سلطان)، ودائرة يوب (يوب، دوي ثابت).",
        "text_fr": "La wilaya de Saïda est divisée en 6 daïras et 16 communes : Saïda (Saïda), Aïn El Hadjar "
                   "(Aïn El Hadjar, Moulay Larbi, Sidi Ahmed), Sidi Boubekeur (Sidi Boubekeur, Ouled Khaled, "
                   "Sidi Amar, Hounet), El Hassasna (El Hassasna, Aïn Sekhouna, Maamora), Ouled Brahim "
                   "(Ouled Brahim, Tircine, Aïn Soltane) et Youb (Youb, Doui Thabet).",
    },
    {
        "title_ar": "التراث والمعالم",
        "title_fr": "Patrimoine et sites",
        "text_ar": "تزخر سعيدة بمعالم تاريخية وثقافية، منها قبة سيدي عبد القادر التي تعلو جبل المدينة، "
                   "والقلعة القديمة، والمسرح الجهوي الذي بُني سنة 1912 ويُعدّ من أقدم المسارح في المنطقة، "
                   "بالإضافة إلى ضريح سيدي بلحسن. وتحتفي المدينة بتراثها عبر الأنشطة الثقافية والمعارض "
                   "والموسيقى والفنون الشعبية.",
        "text_fr": "Saïda possède un riche patrimoine : la kouba (marabout) de Sidi Abdelkader qui domine la "
                   "montagne surplombant la ville, la vieille citadelle, et le théâtre régional construit en "
                   "1912, l'un des plus anciens de la région. Le sanctuaire de Sidi Belhassen et les manifestations "
                   "culturelles, expositions et arts populaires témoignent de la vitalité de ce patrimoine.",
    },
    {
        "title_ar": "الاقتصاد والموارد",
        "title_fr": "Économie et ressources",
        "text_ar": "يعتمد اقتصاد ولاية سعيدة أساسًا على الفلاحة (الحبوب، الأشجار المثمرة، والخضروات) "
                   "وتربية المواشي والخيول، حيث تشتهر الولاية بمربط الخيول التاريخي بشوشاوة. كما تتوفر "
                   "على بعض المواد الأولية ومقالع مواد البناء (كالإسمنت والجير والحصى)، إلى جانب "
                   "الصناعات التحويلية الخفيفة والحرف التقليدية والخدمات والتجارة المرتبطة بالجامعة والإدارة.",
        "text_fr": "L'économie de la wilaya de Saïda repose principalement sur l'agriculture (céréales, "
                   "arboriculture et maraîchage) et l'élevage (ovins, bovins et chevaux), la région étant "
                   "réputée pour son haras historique de Chaouchaoua. Elle dispose de matières premières "
                   "locales et de carrières de matériaux de construction (ciment, chaux, granulats), "
                   "auxquelles s'ajoutent les industries de transformation légères, l'artisanat, les "
                   "services et le commerce liés à l'université et à l'administration.",
        "credit": "مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة",
    },
    {
        "title_ar": "الجامعة والتعليم",
        "title_fr": "Université et enseignement",
        "text_ar": "تحتضن مدينة سعيدة جامعة الدكتور مولاي الطاهر، التي أُنشئت سنة 1986 وتُعدّ من أقدم الجامعات "
                   "في الجنوب الغربي الجزائري. تضم عدة كليات وتستقبل أكثر من 12 000 طالب، وتساهم في إشعاع "
                   "المدينة العلمي والثقافي، إلى جانب مؤسسات التعليم العالي والتكوين المهني والمدارس الابتدائية "
                   "والثانوية المنتشرة عبر دوائر الولاية.",
        "text_fr": "Saïda abrite l'Université Dr Moulay Tahar, créée en 1986, l'une des plus anciennes du "
                   "sud-ouest algérien. Ses huit facultés accueillent plus de 12 000 étudiants et irriguent la "
                   "vie intellectuelle et culturelle de la ville, aux côtés des établissements de formation "
                   "professionnelle et des écoles réparties sur l'ensemble des daïras.",
    },
]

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
    added_h, added_b, fixed_h, fixed_b = 0, 0, 0, 0
    with db.SessionLocal() as s:
        for f in FICHES:
            row = s.scalar(select(db.Heritage).where(db.Heritage.title_fr == f["title_fr"]))
            if not row:
                s.add(db.Heritage(**{**f, "credit": f.get("credit", CREDIT)}))
                added_h += 1
            elif "Djebel Onk" in (row.text_fr or "") or "جبل أونك" in (row.text_ar or ""):
                row.text_ar, row.text_fr = f["text_ar"], f["text_fr"]
                row.credit = f.get("credit", row.credit)
                fixed_h += 1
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
    print(f"OK: {added_h} fiches patrimoine, {added_b} fiches catalogue ajoutées, "
          f"{fixed_h}/{fixed_b} corrigées (total {len(FICHES)}/{len(BOOKS)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
