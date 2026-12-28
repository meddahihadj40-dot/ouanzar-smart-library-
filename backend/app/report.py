"""Monthly activity figures for the library management. Counts only: no visitor names or cards."""
from __future__ import annotations
from datetime import datetime
from sqlalchemy import func, select
from .agents.library import library_info
from .db import (AssistanceRequest, Book, Feedback, FeedbackReason, Interaction, Loan, SessionLocal, now)


def monthly(year: int, month: int) -> dict:
    start = datetime(year, month, 1)
    end = datetime(year + month // 12, month % 12 + 1, 1)
    with SessionLocal() as db:
        def count(model, column, *where):
            return db.scalar(select(func.count()).select_from(model).where(column >= start, column < end, *where))

        def group(col, *where, top=10):
            q = (select(col, func.count()).where(Interaction.created_at >= start, Interaction.created_at < end, *where)
                 .group_by(col).order_by(func.count().desc(), col).limit(top))
            return [{"label": a, "count": b} for a, b in db.execute(q).all()]

        ratings = dict(db.execute(select(Feedback.rating, func.count()).where(Feedback.created_at >= start,
                                  Feedback.created_at < end).group_by(Feedback.rating)).all())
        why = dict(db.execute(select(FeedbackReason.reason, func.count()).where(FeedbackReason.created_at >= start,
                              FeedbackReason.created_at < end).group_by(FeedbackReason.reason)).all())
        return {
            "library": library_info()["name"],
            "month": f"{year}-{month:02d}",
            "questions": count(Interaction, Interaction.created_at),
            "languages": group(Interaction.language),
            "not_found": group(Interaction.query, Interaction.answered.is_(False), Interaction.query != "", top=20),
            "calls": count(AssistanceRequest, AssistanceRequest.created_at),
            "loans": count(Loan, Loan.borrowed_at),
            "returns": count(Loan, Loan.returned_at),
            "feedback": {"good": ratings.get(3, 0), "medium": ratings.get(2, 0), "bad": ratings.get(1, 0)},
            "reasons": {k: why.get(k, 0) for k in ("not_found", "wrong_shelf", "not_understood")},
            "books_now": db.scalar(select(func.count()).select_from(Book)),
            # personal traces are purged after a while: an old month would be undercounted
            "may_be_incomplete": (now() - start).days > 90,
        }
