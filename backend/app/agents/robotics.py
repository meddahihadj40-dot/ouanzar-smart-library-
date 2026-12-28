"""Voice, vision and navigation agents."""
from __future__ import annotations
from .. import libmap, vision
from ..db import RobotRequest, SessionLocal
from ..robot.sim import simulator
from .library import robot_fixed
from .base import Agent, AgentInput, AgentOutput, Context, pick, tool


@tool("map.route")
def map_route(section_code: str, accessible: bool = False) -> dict:
    return libmap.load().route_to(section_code, accessible=accessible)


@tool("robot.simulate")
def robot_simulate(section_code: str, accessible: bool = False) -> dict:
    """Simulation only. The physical driver is never reachable from an agent."""
    with SessionLocal() as db:
        db.add(RobotRequest(section=section_code, status="simulated_only")); db.commit()
    return simulator.goto(section_code, accessible)


tool("vision.analyze", "visitor")(vision.analyze)


class NavigationAgent(Agent):
    name = "navigation"
    responsibility = "Digital routes and simulated robot guidance. No physical movement."
    allowed_tools = ("catalog.find_section", "catalog.search", "catalog.sections", "map.route", "robot.simulate")

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        L = inp.language
        sec = self.use(ctx, "catalog.find_section", inp.params.get("section") or inp.text)
        code = sec.code if sec else None
        if not code:
            books = self.use(ctx, "catalog.search", inp.text, 1)
            code = books[0]["section_code"] if books else None
        if not code:
            names = ", ".join(s["code"] for s in self.use(ctx, "catalog.sections"))
            return AgentOutput(reply=pick(L, f"أي قسم تريد؟ ({names})", f"Quel rayon souhaitez-vous ? ({names})",
                                          f"Which section? ({names})"), answered=False)
        acc = bool(inp.params.get("accessible"))
        route = self.use(ctx, "map.route", code, accessible=acc)
        if robot_fixed():
            msg = pick(L, f"هذا هو الطريق إلى القسم {code} على الخريطة (حوالي {route['distance_m']} م).",
                       f"Voici sur le plan le chemin vers {code} (environ {route['distance_m']} m).",
                       f"Here is the way to {code} on the map (about {route['distance_m']} m).")
            return AgentOutput(reply=msg, data={"route": route, "robot": None, "physical_motion": False, "section_code": code})
        sim = self.use(ctx, "robot.simulate", code, acc) if inp.params.get("robot") else None
        msg = pick(L, f"المسار إلى القسم {code} ظاهر على الخريطة (حوالي {route['distance_m']} م). محاكاة فقط: لا يتحرك أي روبوت حقيقي.",
                   f"L'itinéraire vers {code} est affiché sur le plan (environ {route['distance_m']} m). Simulation : aucun robot réel ne se déplace.",
                   f"The route to {code} is shown on the map (about {route['distance_m']} m). Simulation only: no real robot moves.")
        return AgentOutput(reply=msg, data={"route": route, "robot": sim, "physical_motion": False, "section_code": code})


class VoiceInteractionAgent(Agent):
    name = "voice_interaction"
    responsibility = "Turn replies into speakable text and give speech settings. Audio is handled in the browser."

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        clean = " ".join(inp.text.replace("•", " ").replace("📖", " ").replace("·", "،").split())
        lang = {"ar": "ar-DZ", "fr": "fr-FR", "en": "en-US"}[inp.language]
        return AgentOutput(reply=clean, data={"speech_lang": lang})


class ComputerVisionAgent(Agent):
    name = "computer_vision"
    responsibility = "QR/barcode/shelf-label/cover reading and anonymous presence or motion. No face recognition."
    allowed_tools = ("vision.analyze",)

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        image = inp.params.get("image_bytes")
        if not image:
            return AgentOutput(reply=pick(inp.language, "افتح تبويب الرؤية وشغّل الكاميرا.",
                                          "Ouvrez l'onglet Vision et activez la caméra.", "Open the Vision tab and enable the camera."), answered=False)
        r = self.use(ctx, "vision.analyze", image)
        found = [c["data"] for c in r["codes"]]
        return AgentOutput(reply=", ".join(found) or pick(inp.language, "لم أقرأ أي رمز.", "Aucun code lu.", "No code read."), data=r, answered=bool(found))
