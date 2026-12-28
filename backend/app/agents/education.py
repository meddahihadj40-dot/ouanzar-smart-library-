from __future__ import annotations
from .. import quiz
from .base import Agent, AgentInput, AgentOutput, Context, pick, tool

tool("quiz.questions")(quiz.questions)


class QuizEducationAgent(Agent):
    name = "quiz_education"
    responsibility = "Age-appropriate quizzes, challenges, games and story discovery. Stores no child data."
    allowed_tools = ("quiz.questions", "recommend.suggest")

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        L, age = inp.language, quiz.age_group(inp.params.get("age", "9-11"))
        kind = inp.params.get("kind", "quiz")
        if kind == "challenge":
            return AgentOutput(reply=quiz.challenge(age, L))
        if kind == "game":
            return AgentOutput(reply=quiz.game(L))
        if kind == "stories":
            books = self.use(ctx, "recommend.suggest", age=age, lang=L)
            return AgentOutput(reply="\n".join(f"📖 {b['title']}" for b in books) or pick(
                L, "لا توجد قصص مصنفة لهذا العمر بعد.", "Aucun récit classé pour cet âge pour l'instant.", "No stories catalogued for this age yet."),
                data={"books": books})
        items = self.use(ctx, "quiz.questions", age, L)
        first = items[0]
        choices = "\n".join(f"{i + 1}. {c}" for i, c in enumerate(first["choices"]))
        return AgentOutput(reply=f"{first['question']}\n{choices}", data={"items": items, "age_group": age})
