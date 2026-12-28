"""Agent contract: responsibility, I/O schema, permissions, allow-listed tools,
error handling and logging."""
from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import Any, Callable
from pydantic import BaseModel, Field, ValidationError
from .. import catalog, recommend
from ..ai.providers import AIUnavailable, Router
from ..security import ROLES, audit

log = logging.getLogger("slr1.agents")


class AgentInput(BaseModel):
    text: str = Field(default="", max_length=1000)
    language: str = Field(default="ar", pattern="^(ar|fr|en)$")
    params: dict[str, Any] = Field(default_factory=dict)


class AgentOutput(BaseModel):
    agent: str = ""
    ok: bool = True
    reply: str
    data: dict[str, Any] = Field(default_factory=dict)
    provider: str = "rules"
    answered: bool = True


@dataclass
class Context:
    role: str = "visitor"
    actor: str = "visitor"
    card_code: str | None = None     # only from an authenticated reader token
    private: bool = False
    history: list[dict] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)


class ToolDenied(Exception):
    pass


# The only actions agents can perform. There is deliberately no tool to delete
# records, change permissions, or command physical hardware.
TOOLS: dict[str, tuple[str, Callable]] = {}


def tool(name: str, min_role: str = "visitor"):
    def deco(fn):
        TOOLS[name] = (min_role, fn)
        return fn
    return deco


tool("catalog.search")(catalog.search)
tool("catalog.location")(catalog.location)
tool("catalog.sections")(catalog.sections)
tool("catalog.find_section")(catalog.find_section)
tool("recommend.suggest")(recommend.suggest)
tool("recommend.similar")(recommend.similar)
tool("recommend.path")(recommend.reading_path)


class Agent:
    name = "base"
    responsibility = ""
    min_role = "visitor"
    allowed_tools: tuple[str, ...] = ()
    input_model = AgentInput
    output_model = AgentOutput

    def __init__(self, router: Router):
        self.router = router

    def use(self, ctx: Context, name: str, *a, **kw):
        if name not in self.allowed_tools or name not in TOOLS:
            raise ToolDenied(f"{self.name} may not use {name}")
        min_role, fn = TOOLS[name]
        if ROLES[ctx.role] < ROLES[min_role]:
            raise ToolDenied(f"role {ctx.role} may not use {name}")
        ctx.tools_used.append(name)
        return fn(*a, **kw)

    def run(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        try:
            if ROLES[ctx.role] < ROLES[self.min_role]:
                raise ToolDenied(f"role {ctx.role} may not use agent {self.name}")
            out = self.handle(inp, ctx)
        except ToolDenied as e:
            audit(ctx.actor, "agent.denied", str(e))
            out = AgentOutput(ok=False, answered=False, reply=say(inp.language, "denied"))
        except (ValidationError, ValueError, KeyError) as e:
            log.warning("%s bad input: %s", self.name, e)
            out = AgentOutput(ok=False, answered=False, reply=say(inp.language, "bad_input"))
        except Exception:
            log.exception("%s failed", self.name)
            out = AgentOutput(ok=False, answered=False, reply=say(inp.language, "error"))
        out.agent = self.name
        log.info("agent=%s ok=%s tools=%s provider=%s", self.name, out.ok, ctx.tools_used, out.provider)
        return out

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        raise NotImplementedError

    def describe(self) -> dict:
        return {"name": self.name, "responsibility": self.responsibility, "min_role": self.min_role,
                "tools": list(self.allowed_tools), "input_schema": self.input_model.model_json_schema(),
                "output_schema": self.output_model.model_json_schema()}


T = {
    "denied": ("هذه العملية تحتاج صلاحيات موظف المكتبة.", "Cette action est réservée au personnel.", "This action is restricted to library staff."),
    "bad_input": ("لم أفهم الطلب، أعد صياغته من فضلك.", "Je n'ai pas compris la demande, veuillez reformuler.", "I did not understand, please rephrase."),
    "error": ("حدث خطأ. يمكنك طلب مساعدة أمين المكتبة.", "Une erreur s'est produite. Vous pouvez demander l'aide d'un bibliothécaire.", "Something went wrong. You can ask a librarian for help."),
    "found": ("وجدت {} في فهرس المكتبة:", "J'ai trouvé {} résultat(s) dans le catalogue :", "I found {} result(s) in the catalogue:"),
    "none": ("لم أجد كتاباً مطابقاً في فهرس المكتبة. هل تريد طلب مساعدة أمين المكتبة؟", "Aucun livre correspondant dans le catalogue. Voulez-vous l'aide d'un bibliothécaire ?", "No matching book in the catalogue. Would you like a librarian's help?"),
    "line": ("«{title}» — {author} · الرف {shelf} · {place} · التوفر: {av}", "« {title} » — {author} · cote {shelf} · {place} · disponibilité : {av}", "“{title}” — {author} · shelf {shelf} · {place} · availability: {av}"),
    "howto": ("اطّلع على الخريطة للوصول إلى الرف، وتأكد من التوفر في المكتبة.", "Consultez le plan pour rejoindre le rayon, et vérifiez la disponibilité sur place.", "Use the map to reach the shelf, and confirm availability on site."),
    "no_ai": ("المساعد الذكي غير متاح حالياً. ما زال بإمكاني البحث في الفهرس وإظهار المواقع ومعلومات المكتبة وطلب أمين المكتبة.", "L'IA conversationnelle est indisponible. Je peux toujours chercher au catalogue, situer les rayons, informer sur la bibliothèque et appeler un bibliothécaire.", "Conversational AI is unavailable. I can still search the catalogue, locate shelves, give library information and call a librarian."),
}


def say(lang: str, key: str, *a, **kw) -> str:
    return T[key][{"ar": 0, "fr": 1, "en": 2}.get(lang, 0)].format(*a, **kw)


def pick(lang: str, ar: str, fr: str, en: str) -> str:
    return {"ar": ar, "fr": fr, "en": en}.get(lang, ar)


def book_lines(agent: Agent, ctx: Context, lang: str, books: list[dict]) -> str:
    """Facts are templated from catalogue rows; no language model writes them."""
    places = {s["code"]: s["location"] for s in agent.use(ctx, "catalog.sections")}
    return "\n".join(say(lang, "line", title=b["title"], author=b["author"], shelf=b["shelf_code"],
                         place=places.get(b["section_code"], "?"), av=b["availability"]) for b in books)


__all__ = ["Agent", "AgentInput", "AgentOutput", "Context", "ToolDenied", "TOOLS", "tool", "say", "pick",
           "book_lines", "AIUnavailable"]
