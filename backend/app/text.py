"""Arabic/French/English normalisation and language detection (offline)."""
from __future__ import annotations
import re, unicodedata

_AR_MARKS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKD", _AR_MARKS.sub("", s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي", "’": "'"}))
    return " ".join(re.sub(r"[^\w\s\-]", " ", s).split())


STOP = {normalize(w) for w in """
a an the of on in to for me i we is are do does you have has want need looking find search show book books about some any please can
hello hi where this that with and or something read reading
un une des le la les l d de du au aux je j veux voudrais cherche besoin livre livres sur avez vous est ce qu il y a svp
bonjour salut ou trouver pour moi et avec dans quelque chose lire
اريد ابحث عن كتاب كتابا كتب في من على الى هل لديكم عندكم يوجد لي انا ابغي نحب بغيت حاب واش كاين ديال تاع علي
نحوس حبيت كاش وين راه راني نقرا برك تاعي خويا ختي صح كتوب
اين مرحبا السلام عليكم رجاء فضلك حول قراءه اقرا شي و
""".split()}


def tokens(s: str) -> list[str]:
    out = []
    for w in re.split(r"[\s\-_]+", normalize(s)):
        if len(w) < 2 or w in STOP:
            continue
        for p in ("وال", "بال", "كال", "فال", "ال", "لل"):   # Arabic article / clitics
            if w.startswith(p) and len(w) - len(p) >= 3:
                w = w[len(p):]
                break
        if re.fullmatch(r"[a-z]{4,}[sx]", w):
            w = w[:-1]
        if w not in STOP:
            out.append(w)
    return out


def detect_language(s: str, default: str = "ar") -> str:
    if re.search(r"[\u0600-\u06FF]", s):
        return "ar"
    words = set(normalize(s).replace("'", " ").split())
    fr = words & set("je le la les un une des est ou livre livres bonjour cherche veux sur avec pour merci aide quel quelle horaires bibliothecaire comment emplacement histoire histoires contes roman".split())
    en = words & set("i the is where book books hello looking want about for thanks help what which opening hours librarian how please find history story stories novel science".split())
    if re.search(r"[éèêàçùîô]", s.lower()):
        fr = fr | {"accent"}
    if len(fr) > len(en):
        return "fr"
    if len(en) > len(fr):
        return "en"
    if re.search(r"[a-zA-Z]{2}", s):
        return "fr"            # Latin script without clear markers
    return default if default in ("ar", "fr", "en") else "ar"
