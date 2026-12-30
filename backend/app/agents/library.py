from __future__ import annotations
from sqlalchemy import select
from .. import config
from ..ai.providers import local_ai_mode, local_stt_url
from ..db import SessionLocal, Setting
from .base import Agent, AgentInput, AgentOutput, AIUnavailable, Context, pick, say

SYSTEM = ("You are the assistant of a public library. Answer in {lang}, briefly. You have no access to the "
          "catalogue in this turn: never state that the library owns, lends or shelves a particular book, "
          "and never invent opening hours, addresses or prices.")


DEFAULTS = {"name": ("LIBRARY_NAME", "Bibliothèque publique OUANZAR ABDELKRIM de Saïda"),
            "name_ar": ("LIBRARY_NAME_AR", "مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة"),
            "address": ("LIBRARY_ADDRESS", "Adresse à renseigner par l'établissement"),
            "address_ar": ("LIBRARY_ADDRESS_AR", "العنوان يُحدَّد من طرف المكتبة"),
            "opening_hours": ("LIBRARY_HOURS", "Horaires à renseigner par l'établissement"),
            "opening_hours_ar": ("LIBRARY_HOURS_AR", "أوقات العمل تُحدَّد من طرف المكتبة"),
            "phone": ("LIBRARY_PHONE", "À renseigner"),
            "email": ("LIBRARY_EMAIL", ""),
            "tutelle": ("LIBRARY_TUTELLE", ""),
            "tutelle_ar": ("LIBRARY_TUTELLE_AR", ""),
            "services": ("LIBRARY_SERVICES", "Consultation, recherche documentaire, activités culturelles"),
            "services_ar": ("LIBRARY_SERVICES_AR", "")}


def library_info() -> dict:
    """Staff entry (database) first, then .env, then a clearly labelled placeholder."""
    with SessionLocal() as s:
        saved = {r.key: r.value for r in s.scalars(select(Setting))}
    out = {k: saved.get("library." + k) or config.env(var, default) for k, (var, default) in DEFAULTS.items()}
    out["robot_fixed"] = robot_fixed()
    out["lat"] = config.env("LIBRARY_LAT") or None
    out["lon"] = config.env("LIBRARY_LON") or None
    out["local_mode"] = local_ai_mode()
    out["local_stt"] = local_stt_url() is not None
    out["notice"] = "Les informations non renseignées par l'établissement restent des valeurs d'attente."
    return out


def robot_fixed() -> bool:
    """A robot that stays at the desk: it shows routes and never pretends to move (the default)."""
    with SessionLocal() as s:
        row = s.get(Setting, "robot.fixed")
    return row.value == "1" if row else config.env("ROBOT_FIXED", "true").lower() not in ("false", "0", "no")


class LibraryAssistantAgent(Agent):
    name = "library_assistant"
    responsibility = "Greetings, library information and general conversation."

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        L = inp.language
        intent = inp.params.get("intent")
        if intent == "info":
            i = library_info()
            return AgentOutput(reply=f"{i['name']}\n{i['address']}\n{i['opening_hours']}\n{i['phone']}\n{i['services']}", data=i)
        if intent == "greeting":
            return AgentOutput(reply=pick(L, "مرحباً! كيف أساعدك؟ يمكنني البحث عن كتاب أو إرشادك إلى قسم.",
                                          "Bonjour ! Je peux chercher un livre ou vous guider vers un rayon.",
                                          "Hello! I can find a book or guide you to a section."))
        history = "\n".join(f"{h['role']}: {h['text']}" for h in ctx.history[-6:])
        try:
            text, provider = self.router.generate(SYSTEM.format(lang={"ar": "Arabic", "fr": "French", "en": "English"}[L]),
                                                  f"{history}\nuser: {inp.text}".strip(), complex_task=True, private=ctx.private)
            return AgentOutput(reply=text, provider=provider)
        except AIUnavailable:
            return AgentOutput(reply=say(L, "no_ai"), answered=False)
