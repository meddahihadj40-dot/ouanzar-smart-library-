from __future__ import annotations
from ..text import tokens
from .base import Agent, AgentInput, AgentOutput, Context, book_lines, pick, say


class BookSearchAgent(Agent):
    name = "book_search"
    responsibility = "Search the real catalogue, report availability and shelf location."
    allowed_tools = ("catalog.search", "catalog.sections", "catalog.location")

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        L = inp.language
        query = inp.params.get("query") or inp.text
        terms = " ".join(tokens(query)) or query
        books = self.use(ctx, "catalog.search", terms, 5)
        partial = False
        if not books and len(tokens(query)) > 1:           # relax to any single term
            seen = {}
            for t in tokens(query):
                for b in self.use(ctx, "catalog.search", t, 5):
                    seen.setdefault(b["id"], b)
            books, partial = list(seen.values())[:5], True
        if not books:
            return AgentOutput(reply=say(L, "none"), data={"books": [], "query": terms}, answered=False)
        head = say(L, "found", len(books))
        if partial:
            head = pick(L, "لا توجد نتيجة مطابقة تماماً؛ هذه نتائج قريبة:", "Pas de résultat exact ; voici des titres proches :",
                        "No exact match; here are related titles:")
        for b in books[:3]:
            self.use(ctx, "catalog.location", int(b["id"]))   # counts demand
        return AgentOutput(reply=f"{head}\n{book_lines(self, ctx, L, books)}\n{say(L, 'howto')}",
                           data={"books": books, "query": terms, "partial": partial})


class RecommendationAgent(Agent):
    name = "recommendation"
    responsibility = "Explained suggestions, similar books and reading paths."
    allowed_tools = ("recommend.suggest", "recommend.similar", "recommend.path", "catalog.search", "catalog.sections")

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        L, p = inp.language, inp.params
        if p.get("similar_to"):
            books = self.use(ctx, "recommend.similar", int(p["similar_to"]), L)
        else:
            noise = {"اقترح", "انصحني", "recommend", "suggest", "suggestion", "conseille", "conseiller", "recommande", "moi", "me"}
            interests = p.get("interests") or [t for t in tokens(inp.text) if t not in noise]
            books = self.use(ctx, "recommend.suggest", interests=interests, language=p.get("book_language"),
                             age=p.get("age"), card_code=ctx.card_code, lang=L)
        if not books:
            return AgentOutput(reply=pick(L, "أخبرني بموضوع يهمك (تاريخ، علوم، قصص…) لأقترح من الفهرس.",
                                          "Indiquez un sujet (histoire, sciences, contes…) pour une suggestion tirée du catalogue.",
                                          "Tell me a topic (history, science, stories…) for a suggestion from the catalogue."),
                               data={"books": []}, answered=False)
        body = "\n".join(f"• {b['title']} — {'؛ '.join(b['why'])}" for b in books)
        return AgentOutput(reply=body, data={"books": books})
