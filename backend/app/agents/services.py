"""Reader services, inventory and librarian support."""
from __future__ import annotations
from sqlalchemy import func, select
from ..db import AssistanceRequest, Book, InventoryScan, Loan, Reader, SessionLocal, now
from ..security import redact
from ..text import normalize
from .base import Agent, AgentInput, AgentOutput, Context, pick, tool


@tool("assistance.create")
def create_assistance(reason: str) -> dict:
    with SessionLocal() as db:
        item = AssistanceRequest(reason=redact(reason))
        db.add(item); db.commit(); db.refresh(item)
        return {"request_id": item.id, "status": item.status}


@tool("reader.loans")
def reader_loans(card_code: str) -> list[dict]:
    with SessionLocal() as db:
        rows = db.execute(select(Loan, Book).join(Reader, Reader.id == Loan.reader_id).join(Book, Book.id == Loan.book_id)
                          .where(Reader.card_code == card_code, Loan.returned_at.is_(None))).all()
        return [{"title": b.title, "borrowed_at": l.borrowed_at.date().isoformat(),
                 "due_at": l.due_at.date().isoformat() if l.due_at else None,
                 "overdue": bool(l.due_at and l.due_at < now())} for l, b in rows]


@tool("inventory.scan", "librarian")
def inventory_scan(code: str, shelf_seen: str = "") -> dict:
    """Records an observation only; catalogue rows are never modified."""
    code, shelf_seen = code.strip()[:64], shelf_seen.strip()[:80]
    with SessionLocal() as db:
        b = db.scalar(select(Book).where(Book.isbn == code))
        result = "unknown" if not b else "misplaced" if shelf_seen and shelf_seen != b.shelf_code else "ok"
        db.add(InventoryScan(code=code, book_id=b.id if b else None, shelf_seen=shelf_seen, result=result))
        db.commit()
        return {"result": result, "code": code, "title": b.title if b else None,
                "expected_shelf": b.shelf_code if b else None, "seen_shelf": shelf_seen or None}


@tool("inventory.report", "librarian")
def inventory_report() -> dict:
    with SessionLocal() as db:
        counts = dict(db.execute(select(InventoryScan.result, func.count()).group_by(InventoryScan.result)).all())
        rows = db.scalars(select(InventoryScan).where(InventoryScan.result != "ok").order_by(InventoryScan.id.desc()).limit(50))
        return {"counts": counts, "anomalies": [{"code": r.code, "result": r.result, "shelf_seen": r.shelf_seen} for r in rows]}


@tool("librarian.pending", "librarian")
def pending_requests() -> list[dict]:
    with SessionLocal() as db:
        rows = db.scalars(select(AssistanceRequest).where(AssistanceRequest.status == "pending").order_by(AssistanceRequest.id))
        return [{"id": r.id, "reason": r.reason, "created_at": r.created_at.isoformat()} for r in rows]


class ReaderServicesAgent(Agent):
    name = "reader_services"
    responsibility = "Call a librarian; show an authenticated reader's own loans."
    allowed_tools = ("assistance.create", "reader.loans")

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        L = inp.language
        if inp.params.get("intent") == "loans":
            if not ctx.card_code:
                return AgentOutput(reply=pick(L, "سجّل الدخول ببطاقة القارئ لعرض إعاراتك.",
                                              "Connectez-vous avec votre carte lecteur pour voir vos emprunts.",
                                              "Sign in with your reader card to see your loans."), answered=False)
            loans = self.use(ctx, "reader.loans", ctx.card_code)
            body = "\n".join(f"• {x['title']} → {x['due_at'] or x['borrowed_at']}{' ⚠️' if x['overdue'] else ''}" for x in loans)
            return AgentOutput(reply=body or pick(L, "لا توجد إعارات جارية.", "Aucun emprunt en cours.", "No current loans."),
                               data={"loans": loans})
        r = self.use(ctx, "assistance.create", inp.params.get("reason") or inp.text or "Reader requested assistance")
        return AgentOutput(reply=pick(L, f"سجّلت طلبك رقم {r['request_id']}. سيظهر لموظف المكتبة.",
                                      f"Demande n° {r['request_id']} enregistrée. Elle apparaît dans le tableau du personnel.",
                                      f"Request #{r['request_id']} recorded. It appears on the staff board."), data=r)


class InventoryAgent(Agent):
    name = "inventory"
    responsibility = "Record shelf/ISBN observations and report anomalies (staff only)."
    min_role = "librarian"
    allowed_tools = ("inventory.scan", "inventory.report")

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        L = inp.language
        if inp.params.get("code"):
            r = self.use(ctx, "inventory.scan", str(inp.params["code"]), str(inp.params.get("shelf", "")))
            return AgentOutput(reply=f"{r['code']}: {r['result']}", data=r)
        r = self.use(ctx, "inventory.report")
        return AgentOutput(reply=pick(L, f"حصيلة الجرد: {r['counts']}", f"Bilan d'inventaire : {r['counts']}",
                                      f"Inventory summary: {r['counts']}"), data=r)


class LibrarianSupportAgent(Agent):
    name = "librarian_support"
    responsibility = "Staff view of pending assistance requests."
    min_role = "librarian"
    allowed_tools = ("librarian.pending",)

    def handle(self, inp: AgentInput, ctx: Context) -> AgentOutput:
        rows = self.use(ctx, "librarian.pending")
        body = "\n".join(f"#{r['id']}: {r['reason']}" for r in rows)
        return AgentOutput(reply=body or pick(inp.language, "لا توجد طلبات معلقة.", "Aucune demande en attente.", "No pending requests."),
                           data={"requests": rows})
