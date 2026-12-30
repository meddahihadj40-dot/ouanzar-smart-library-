"""V2.3/2.4: library card, announcements shown on the robot screen, and anonymous one-touch visitor feedback."""
from __future__ import annotations
from datetime import date
from pathlib import Path
from typing import Optional
import json
import cv2
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, select
from .. import config, report
from ..agents.library import library_info
from ..db import Announcement, Book, Feedback, FeedbackReason, Section, SessionLocal, Setting
from ..security import audit, limit, require

router = APIRouter(prefix="/api/v2")


class AnnouncementIn(BaseModel):
    title_ar: str = Field(default="", max_length=300)
    title_fr: str = Field(default="", max_length=300)
    starts: Optional[date] = None
    ends: Optional[date] = None

    @model_validator(mode="after")
    def check(self):
        if not (self.title_ar.strip() or self.title_fr.strip()):
            raise ValueError("A title in Arabic or French is required")
        if self.starts and self.ends and self.ends < self.starts:
            raise ValueError("End date is before start date")
        return self


class ActiveIn(BaseModel):
    active: bool


class FeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=3)
    language: str = Field(default="ar", pattern="^(ar|fr|en)$")


class ReasonIn(BaseModel):
    reason: str = Field(pattern="^(not_found|wrong_shelf|not_understood)$")
    language: str = Field(default="ar", pattern="^(ar|fr|en)$")


def _row(a: Announcement) -> dict:
    return {"id": a.id, "title_ar": a.title_ar, "title_fr": a.title_fr, "active": a.active,
            "starts": a.starts.isoformat() if a.starts else None, "ends": a.ends.isoformat() if a.ends else None}


@router.get("/announcements")
def current():
    today = date.today()
    with SessionLocal() as db:
        rows = db.scalars(select(Announcement).where(Announcement.active).order_by(Announcement.starts, Announcement.id))
        return {"items": [_row(a) for a in rows if (not a.starts or a.starts <= today) and (not a.ends or a.ends >= today)][:20]}


@router.get("/announcements/all")
def every(p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        return {"items": [_row(a) for a in db.scalars(select(Announcement).order_by(Announcement.id.desc()).limit(100))]}


@router.post("/announcements", status_code=201)
def create(body: AnnouncementIn, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        a = Announcement(title_ar=body.title_ar.strip(), title_fr=body.title_fr.strip(), starts=body.starts, ends=body.ends)
        db.add(a); db.commit()
        out = _row(a)
    audit(p["sub"], "announcement.create", str(out["id"]))
    return out


@router.patch("/announcements/{item_id}")
def set_active(item_id: int, body: ActiveIn, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        a = db.get(Announcement, item_id)
        if not a:
            raise HTTPException(404, "Announcement not found")
        a.active = body.active; db.commit()
        out = _row(a)
    audit(p["sub"], "announcement.active", f"{item_id}:{body.active}")
    return out


@router.post("/feedback", status_code=201, dependencies=[Depends(limit("feedback", 10))])
def feedback(body: FeedbackIn):
    with SessionLocal() as db:
        db.add(Feedback(rating=body.rating, language=body.language)); db.commit()
    return {"saved": True}


@router.post("/feedback/reason", status_code=201, dependencies=[Depends(limit("feedback_reason", 10))])
def feedback_reason(body: ReasonIn):
    with SessionLocal() as db:
        db.add(FeedbackReason(reason=body.reason, language=body.language)); db.commit()
    return {"saved": True}


@router.get("/feedback/summary")
def summary(p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        counts = dict(db.execute(select(Feedback.rating, func.count()).group_by(Feedback.rating)).all())
        why = dict(db.execute(select(FeedbackReason.reason, func.count()).group_by(FeedbackReason.reason)).all())
    return {"total": sum(counts.values()), "good": counts.get(3, 0), "medium": counts.get(2, 0), "bad": counts.get(1, 0),
            "reasons": {k: why.get(k, 0) for k in ("not_found", "wrong_shelf", "not_understood")}}


class LibraryCard(BaseModel):
    """Only the fields that are sent are changed; an empty value restores the default."""
    model_config = ConfigDict(extra="forbid")
    name: Optional[str] = Field(default=None, max_length=200)
    name_ar: Optional[str] = Field(default=None, max_length=200)
    address: Optional[str] = Field(default=None, max_length=300)
    address_ar: Optional[str] = Field(default=None, max_length=300)
    opening_hours: Optional[str] = Field(default=None, max_length=600)
    opening_hours_ar: Optional[str] = Field(default=None, max_length=600)
    phone: Optional[str] = Field(default=None, max_length=60)
    email: Optional[str] = Field(default=None, max_length=120)
    tutelle: Optional[str] = Field(default=None, max_length=300)
    tutelle_ar: Optional[str] = Field(default=None, max_length=300)
    services: Optional[str] = Field(default=None, max_length=600)
    services_ar: Optional[str] = Field(default=None, max_length=600)
    robot_fixed: Optional[bool] = None
    local_mode: Optional[bool] = None


class SectionIn(BaseModel):
    code: str = Field(min_length=2, max_length=12, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=160)
    location: str = Field(default="À préciser", max_length=240)


@router.put("/library/info")
def save_card(body: LibraryCard, p: dict = Depends(require("librarian"))):
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    with SessionLocal() as db:
        for key, value in changes.items():
            if key == "robot_fixed":
                db.merge(Setting(key="robot.fixed", value="1" if value else "0"))
            elif key == "local_mode":
                db.merge(Setting(key="ai.local_only", value="1" if value else "0"))
            else:
                db.merge(Setting(key="library." + key, value=value.strip()))
        db.commit()
    audit(p["sub"], "library.info", ",".join(changes))
    return library_info()


@router.get("/books/{book_id}/qr.png", dependencies=[Depends(limit("bookqr", 30))])
def book_qr(book_id: int):
    """The reference a visitor takes away: plain text, readable offline by any phone, no link, no tracking."""
    with SessionLocal() as db:
        b = db.get(Book, book_id)
        if not b:
            raise HTTPException(404, "Book not found")
        text = f"{b.title[:120]}\n{b.author[:80]}\n{b.shelf_code}\n{library_info()['name'][:80]}"
    code = cv2.QRCodeEncoder.create().encode(text)
    code = cv2.resize(cv2.copyMakeBorder(code, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255), None, fx=8, fy=8,
                      interpolation=cv2.INTER_NEAREST)
    return Response(cv2.imencode(".png", code)[1].tobytes(), media_type="image/png")


@router.get("/report")
def monthly_report(month: str = Query(pattern=r"^20\d\d-(0[1-9]|1[0-2])$"), p: dict = Depends(require("librarian"))):
    y, m = map(int, month.split("-"))
    audit(p["sub"], "report.monthly", month)
    return report.monthly(y, m)


@router.put("/sections")
def save_section(body: SectionIn, p: dict = Depends(require("librarian"))):
    """Adds a shelf section, or renames it when the code already exists. Sections are never deleted."""
    code = body.code.upper()
    with SessionLocal() as db:
        s = db.scalar(select(Section).where(Section.code.ilike(code)))
        created = s is None
        if created:
            s = Section(code=code)
            db.add(s)
        s.name, s.location = body.name.strip(), body.location.strip() or "À préciser"
        db.commit()
    audit(p["sub"], "section.save", code)
    return {"code": code, "name": body.name.strip(), "created": created}


@router.get("/stories")
def stories():
    """Verified short stories written by the library in data/stories.json, or the library card itself."""
    path = config.data_dir() / "stories.json"
    if path.is_file():
        try:
            rows = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(rows, list):
                return {"items": [{k: str(x.get(k, ""))[:4000] for k in
                                   ("title_ar", "title_fr", "text_ar", "text_fr", "credit")}
                                  for x in rows[:10] if isinstance(x, dict) and x.get("text_ar")]}
        except (ValueError, OSError):
            pass
    i = library_info()
    return {"items": [{
        "title_ar": i["name"], "title_fr": i["name"],
        "text_ar": f"{i['name']}. {i['address']}. {i['opening_hours']}. {i['services']}.",
        "text_fr": f"{i['name']}. {i['address']}. {i['opening_hours']}. {i['services']}.",
        "credit": "مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة",
    }]}
