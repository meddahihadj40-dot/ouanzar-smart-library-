"""OUANZAR AI BRAIN: rules first (offline, deterministic), language model only when rules are unsure."""
from __future__ import annotations
import re
from .agents.base import AgentInput, AgentOutput, AIUnavailable, Context
from .agents.books import BookSearchAgent, RecommendationAgent
from .agents.education import QuizEducationAgent
from .agents.library import LibraryAssistantAgent
from .agents.robotics import ComputerVisionAgent, NavigationAgent, VoiceInteractionAgent
from .agents.services import InventoryAgent, LibrarianSupportAgent, ReaderServicesAgent
from .ai.providers import Router, router as default_router
from .db import Interaction, SessionLocal
from .security import redact
from .text import detect_language, normalize

# intent -> (agent, params, patterns). Order matters: first match wins.
RULES: list[tuple[str, str, dict, str]] = [
    ("pending", "librarian_support", {}, "الطلبات المعلقه|طلبات المساعده|demandes en attente|pending requests"),
    ("inventory", "inventory", {}, "جرد|inventaire|inventory"),
    ("loans", "reader_services", {}, "اعاراتي|استعاراتي|واش سلفت|الكتوب اللي عندي|mes emprunts|my loans"),
    ("librarian", "reader_services", {}, "امين المكتبه|موظف|عيطلي|عيط لي|نحتاج واحد يعاوني|مساعده بشريه|bibliothecaire|librarian|a member of staff"),
    ("quiz", "quiz_education", {"kind": "quiz"}, "مسابقه|اختبار|سوال ثقافي|quiz|devinette"),
    ("challenge", "quiz_education", {"kind": "challenge"}, "تحدي|defi|challenge"),
    ("game", "quiz_education", {"kind": "game"}, "لعبه|\\bjeu\\b|\\bgame\\b"),
    ("recommend", "recommendation", {}, "اقترح|انصحني|تنصحني|واش نقرا|recommand|conseille|suggest|recommend"),
    ("info", "library_assistant", {}, "ساعات|اوقات العمل|متي تفتح|وقتاش|فوقاش|هاتف|عنوان المكتبه|horaire|adresse|telephone|opening hours|address|phone"),
    ("navigate", "navigation", {}, "وديني|ديني ل|وين قسم|وين راه قسم|وين جا قسم|خذني|دلني|وجهني|الطريق الي|اين قسم|اين الرف|emmene|guide moi|ou est le rayon|ou se trouve|take me|where is the .*section|how do i get"),
    ("search", "book_search", {}, "كتاب|كتب|كتوب|نحوس|روايه|قصه|قصص|ابحث|livre|roman|ouvrage|cherche|book|novel|looking for|find"),
    ("greeting", "library_assistant", {}, "^(مرحبا|السلام عليكم|bonjour|salut|hello|hi)\\b.{0,12}$"),
]


class Brain:
    def __init__(self, router: Router | None = None):
        self.router = router or default_router
        classes = [LibraryAssistantAgent, BookSearchAgent, RecommendationAgent, ReaderServicesAgent, InventoryAgent,
                   VoiceInteractionAgent, ComputerVisionAgent, NavigationAgent, QuizEducationAgent, LibrarianSupportAgent]
        self.agents = {c.name: c(self.router) for c in classes}

    def route(self, text: str, private: bool = False) -> tuple[str, str, dict, str]:
        n = normalize(text)
        for intent, agent, params, pattern in RULES:
            if re.search(pattern, n):
                return intent, agent, dict(params), "rules"
        # Ask a model to pick among SAFE public intents only; staff intents are rule-only.
        safe = {i: (a, p) for i, a, p, _ in RULES if i not in ("pending", "inventory")}
        try:
            label, provider = self.router.generate(
                "Classify a library visitor message. Reply with exactly one word from: "
                + ", ".join(safe) + ", chat.", text, private=private)
            label = re.sub(r"[^a-z]", "", label.lower())
            if label in safe:
                a, p = safe[label]
                return label, a, dict(p), provider
            return "chat", "library_assistant", {}, provider
        except AIUnavailable:
            pass
        # Offline: a bare topic such as "تاريخ الجزائر" is most likely a catalogue search.
        if 0 < len(n.split()) <= 6:
            return "search", "book_search", {}, "rules"
        return "chat", "library_assistant", {}, "rules"

    def handle(self, text: str, ctx: Context, language: str | None = None, agent: str | None = None,
               params: dict | None = None, child_mode: bool = False) -> dict:
        lang = language if language in ("ar", "fr", "en") else detect_language(text)
        params = dict(params or {})
        if agent != "computer_vision":
            params.pop("image_bytes", None)
        if child_mode:
            ctx.private = True          # children's words never go to a cloud service
            ctx.history = []
        if agent:
            if agent not in self.agents:
                raise KeyError(agent)
            intent = params.get("intent", "direct")
        else:
            intent, agent, extra, _ = self.route(text, ctx.private)
            params = {**extra, "intent": intent, **params}
        out: AgentOutput = self.agents[agent].run(AgentInput(text=text, language=lang, params=params), ctx)
        with SessionLocal() as db:
            db.add(Interaction(agent=agent, intent=str(intent)[:40], language=lang, provider=out.provider,
                               answered=out.answered,
                               query="" if child_mode else redact(str(out.data.get("query") or text)),
                               detail=",".join(ctx.tools_used)[:300]))
            db.commit()
        return {**out.model_dump(), "intent": intent, "language": lang, "tools_used": ctx.tools_used}
