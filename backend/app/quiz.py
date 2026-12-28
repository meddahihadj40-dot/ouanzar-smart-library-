"""Small trilingual question bank per age group. Extend with data/quiz.json."""
from __future__ import annotations
import json, random
from . import config

# (ages, category, {lang: (question, [choices: first is correct], explanation)})
BANK = [
 ("6-8", "culture", {"ar": ("ما عاصمة الجزائر؟", ["الجزائر", "وهران", "قسنطينة"], "مدينة الجزائر هي العاصمة."),
   "fr": ("Quelle est la capitale de l'Algérie ?", ["Alger", "Oran", "Constantine"], "Alger est la capitale."),
   "en": ("What is the capital of Algeria?", ["Algiers", "Oran", "Constantine"], "Algiers is the capital.")}),
 ("6-8", "literary", {"ar": ("ماذا نسمي من يكتب القصص؟", ["الكاتب", "النجار", "الطبيب"], "الكاتب يؤلف القصص."),
   "fr": ("Comment appelle-t-on celui qui écrit des histoires ?", ["Un auteur", "Un menuisier", "Un médecin"], "L'auteur écrit les histoires."),
   "en": ("What do we call someone who writes stories?", ["An author", "A carpenter", "A doctor"], "An author writes stories.")}),
 ("6-8", "literary", {"ar": ("أين نجد عنوان الكتاب أولاً؟", ["على الغلاف", "في الحقيبة", "على الرف فقط"], "العنوان مكتوب على الغلاف."),
   "fr": ("Où voit-on d'abord le titre d'un livre ?", ["Sur la couverture", "Dans le cartable", "Seulement sur l'étagère"], "Le titre est sur la couverture."),
   "en": ("Where do you first see a book's title?", ["On the cover", "In the schoolbag", "Only on the shelf"], "The title is on the cover.")}),
 ("9-11", "literary", {"ar": ("من ترجم «كليلة ودمنة» إلى العربية؟", ["ابن المقفع", "الجاحظ", "المتنبي"], "ترجمه ابن المقفع."),
   "fr": ("Qui a traduit « Kalila et Dimna » en arabe ?", ["Ibn al-Muqaffa", "Al-Jahiz", "Al-Mutanabbi"], "La version arabe est d'Ibn al-Muqaffa."),
   "en": ("Who translated “Kalila and Dimna” into Arabic?", ["Ibn al-Muqaffa", "Al-Jahiz", "Al-Mutanabbi"], "Ibn al-Muqaffa made the Arabic version.")}),
 ("9-11", "culture", {"ar": ("في أي قارة تقع الجزائر؟", ["إفريقيا", "آسيا", "أوروبا"], "الجزائر في شمال إفريقيا."),
   "fr": ("Sur quel continent se trouve l'Algérie ?", ["L'Afrique", "L'Asie", "L'Europe"], "L'Algérie est en Afrique du Nord."),
   "en": ("On which continent is Algeria?", ["Africa", "Asia", "Europe"], "Algeria is in North Africa.")}),
 ("9-11", "literary", {"ar": ("ما الذي يشرح معاني الكلمات؟", ["القاموس", "الأطلس", "التقويم"], "القاموس يشرح الكلمات."),
   "fr": ("Quel ouvrage explique le sens des mots ?", ["Le dictionnaire", "L'atlas", "Le calendrier"], "Le dictionnaire définit les mots."),
   "en": ("Which book explains what words mean?", ["A dictionary", "An atlas", "A calendar"], "A dictionary defines words.")}),
 ("12-15", "literary", {"ar": ("من ألّف «المقدمة»؟", ["ابن خلدون", "ابن سينا", "ابن رشد"], "المقدمة لابن خلدون."),
   "fr": ("Qui a écrit la « Muqaddima » ?", ["Ibn Khaldoun", "Ibn Sina", "Ibn Rushd"], "La Muqaddima est d'Ibn Khaldoun."),
   "en": ("Who wrote the “Muqaddimah”?", ["Ibn Khaldun", "Ibn Sina", "Ibn Rushd"], "Ibn Khaldun wrote it.")}),
 ("12-15", "culture", {"ar": ("في أي سنة استقلت الجزائر؟", ["1962", "1954", "1945"], "الاستقلال سنة 1962، والثورة بدأت 1954."),
   "fr": ("En quelle année l'Algérie est-elle devenue indépendante ?", ["1962", "1954", "1945"], "Indépendance en 1962 ; la Révolution débute en 1954."),
   "en": ("In which year did Algeria become independent?", ["1962", "1954", "1945"], "Independence in 1962; the Revolution began in 1954.")}),
 ("12-15", "literary", {"ar": ("من صاحب رواية «نجمة»؟", ["كاتب ياسين", "مولود فرعون", "الطاهر وطار"], "«نجمة» (1956) لكاتب ياسين."),
   "fr": ("Qui est l'auteur du roman « Nedjma » ?", ["Kateb Yacine", "Mouloud Feraoun", "Tahar Ouettar"], "« Nedjma » (1956) est de Kateb Yacine."),
   "en": ("Who wrote the novel “Nedjma”?", ["Kateb Yacine", "Mouloud Feraoun", "Tahar Ouettar"], "“Nedjma” (1956) is by Kateb Yacine.")}),
]

CHALLENGES = {
 "6-8": ("اقرأ قصة قصيرة وارسم شخصيتك المفضلة.", "Lis un petit conte et dessine ton personnage préféré.", "Read a short story and draw your favourite character."),
 "9-11": ("اقرأ فصلاً واحكِه لشخص كبير بثلاث جمل.", "Lis un chapitre et raconte-le à un adulte en trois phrases.", "Read a chapter and retell it to a grown-up in three sentences."),
 "12-15": ("قارن بين كتابين في الموضوع نفسه واذكر فرقين.", "Compare deux livres sur un même sujet et cite deux différences.", "Compare two books on one topic and name two differences."),
}
GAMES = {
 "ar": ("لعبة أول حرف: اذكر عنوان قصة يبدأ بحرف", "ابتثجحدرسصعقكلمنهوي"),
 "fr": ("Jeu de la première lettre : trouve un titre commençant par", "ABCDEFGHILMNOPRSTV"),
 "en": ("First-letter game: name a story title starting with", "ABCDEFGHILMNOPRSTW"),
}


def age_group(value: str) -> str:
    return value if value in CHALLENGES else {"children": "6-8", "teens": "12-15"}.get(value, "9-11")


def bank() -> list:
    extra = []
    for f in (config.ROOT / "data" / "quiz.json", config.data_dir() / "quiz.json"):
        if f.exists():
            try:
                extra += [(x["ages"], x.get("category", "custom"), x["text"]) for x in json.loads(f.read_text(encoding="utf-8"))]
            except (ValueError, KeyError, TypeError):
                pass
    return BANK + extra


def questions(age: str, lang: str, n: int = 3) -> list[dict]:
    pool = [b for b in bank() if b[0] == age_group(age) and lang in b[2]]
    out = []
    for ages, cat, text in random.sample(pool, min(n, len(pool))):
        q, choices, why = text[lang]
        order = random.sample(range(len(choices)), len(choices))
        out.append({"question": q, "choices": [choices[i] for i in order], "answer_index": order.index(0),
                    "explanation": why, "category": cat, "age_group": ages})
    return out


def challenge(age: str, lang: str) -> str:
    return CHALLENGES[age_group(age)][{"ar": 0, "fr": 1, "en": 2}[lang]]


def game(lang: str) -> str:
    title, letters = GAMES[lang]
    return f"{title} « {random.choice(letters)} »"
