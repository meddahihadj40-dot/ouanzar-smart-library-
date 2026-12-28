"""V1 endpoints: same paths and response fields. Only change: POST /api/books now needs staff login."""
from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from .. import catalog
from ..agents.library import library_info, robot_fixed
from ..agents.services import create_assistance
from ..db import Book, RobotRequest, Section, SessionLocal
from ..security import audit, limit, require

router = APIRouter()


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    author: str = Field(default="Auteur inconnu", max_length=240)
    isbn: Optional[str] = Field(default=None, max_length=32)
    subject: str = Field(default="", max_length=300)
    language: str = Field(default="ar", max_length=40)
    publisher: str = Field(default="", max_length=200)
    publication_year: Optional[int] = None
    shelf_code: str = Field(default="À définir", max_length=80)
    availability: str = Field(default="À vérifier", max_length=50)
    section_code: Optional[str] = Field(default=None, max_length=30)
    keywords: str = Field(default="", max_length=400)
    audience: str = Field(default="all", pattern="^(all|6-8|9-11|12-15|adult)$")


class AssistanceIn(BaseModel):
    reason: str = Field(min_length=2, max_length=1000)


class NavigationIn(BaseModel):
    section: str = Field(min_length=1, max_length=160)


def add_book(db, payload: BookCreate) -> Book:
    section_id = None
    if payload.section_code:
        section = db.scalar(select(Section).where(Section.code.ilike(payload.section_code)))
        if not section:
            raise HTTPException(404, "Section code not found")
        section_id = section.id
    if payload.isbn and db.scalar(select(Book.id).where(Book.isbn == payload.isbn)):
        raise HTTPException(409, "ISBN already exists")
    book = Book(**payload.model_dump(exclude={"section_code"}), section_id=section_id)
    db.add(book)
    return book


@router.get("/api/library/info")
def info():
    return library_info()


@router.get("/api/library/stats")
def public_stats():
    from sqlalchemy import func
    from ..db import Book, Heritage, Section, Activity, Announcement
    with SessionLocal() as db:
        return {
            "books": db.scalar(select(func.count()).select_from(Book)),
            "sections": db.scalar(select(func.count()).select_from(Section)),
            "heritage": db.scalar(select(func.count()).select_from(Heritage)),
            "activities": db.scalar(select(func.count()).select_from(Activity)),
            "announcements": db.scalar(select(func.count()).select_from(Announcement)),
            "languages": [r[0] for r in db.execute(select(Book.language).distinct()).all() if r[0]],
        }


@router.get("/api/library/sections")
def sections():
    return {"items": catalog.sections()}


@router.get("/api/books/{book_id}/cover")
def book_cover(book_id: int):
    from fastapi.responses import FileResponse
    from .. import config
    custom = config.data_dir() / "covers" / f"{book_id}.jpg"
    if custom.is_file():
        return FileResponse(custom, media_type="image/jpeg")
    with SessionLocal() as db:
        b = db.get(Book, book_id)
        code = (b.section.code if b and b.section else "") or "GEN"
    themed = config.ROOT / "web" / "covers" / f"{code}.jpg"
    if not themed.is_file():
        themed = config.ROOT / "web" / "covers" / "GEN.jpg"
    return FileResponse(themed, media_type="image/jpeg")


@router.get("/api/books/search", dependencies=[Depends(limit("search", 120))])
def search(q: str = Query(default="", max_length=200), limit: int = Query(default=20, ge=1, le=100),
           section: Optional[str] = Query(default=None, max_length=30),
           language: Optional[str] = Query(default=None, max_length=40),
           audience: Optional[str] = Query(default=None, max_length=20)):
    items = catalog.search(q, max(limit, 500), audience)
    if section:
        s = section.strip().lower()
        items = [b for b in items if (b.get("section_code") or "").lower() == s]
    if language:
        l = language.strip().lower()
        items = [b for b in items if (b.get("language") or "").lower() == l]
    return {"count": len(items[:limit]), "items": items[:limit]}


@router.post("/api/books")
def create_book(payload: BookCreate, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        book = add_book(db, payload)
        db.commit(); db.refresh(book)
        result = {"id": str(book.id), "title": book.title, "isbn": book.isbn,
                  "section_code": book.section.code if book.section else None}
    audit(p["sub"], "book.create", result["id"])
    return result


@router.get("/api/books/{book_id}/location")
def location(book_id: str):
    if not book_id.isdigit() or len(book_id) > 12:
        raise HTTPException(400, "book_id must be a numeric catalogue ID")
    r = catalog.location(int(book_id))
    if not r:
        raise HTTPException(404, "Book not found")
    return r


@router.get("/api/quiz/sample")
def quiz_sample(age_group: str = "general"):
    from .. import quiz
    item = quiz.questions(age_group if age_group != "general" else "9-11", "ar", 1)[0]
    return {"age_group": age_group, "item": item, "demo": True}


@router.post("/api/assistance/request", dependencies=[Depends(limit("assist", 6))])
def assistance(payload: AssistanceIn):
    r = create_assistance(payload.reason)
    return {**r, "message": "La demande est enregistrée. Le personnel doit consulter le tableau de suivi ou la base de données."}


@router.post("/api/robot/navigate", dependencies=[Depends(limit("navigate", 30))])
def navigate(payload: NavigationIn):
    """V1 contract: records a SIMULATED request. Also starts the virtual robot."""
    from ..agents.robotics import robot_simulate
    with SessionLocal() as db:
        section = db.scalar(select(Section).where((Section.code.ilike(payload.section)) | (Section.name.ilike(payload.section))))
        if not section:
            raise HTTPException(404, "Section inconnue. Consultez /api/library/sections.")
        name, loc, code = section.name, section.location, section.code
    if robot_fixed():
        return {"request_id": None, "requested_section": name, "location": loc, "section_code": code, "status": "route_only",
                "physical_motion": False, "simulation_error": None, "message": "Robot fixe : le chemin est affiché sur le plan."}
    sim_error = None
    try:
        sim = robot_simulate(code)
        sim_error = None if sim["accepted"] else sim["reason"]
    except ValueError as e:
        sim_error = str(e)
    with SessionLocal() as db:
        rid = db.scalar(select(RobotRequest.id).order_by(RobotRequest.id.desc()).limit(1))
    return {"request_id": rid, "requested_section": name, "location": loc, "status": "simulated_only",
            "physical_motion": False, "simulation_error": sim_error,
            "message": "Simulation uniquement. Aucun mouvement physique."}


@router.post("/api/inventory/scan", dependencies=[Depends(limit("scan", 60))])
def scan(payload: dict):
    """V1 read-only ISBN lookup (changes nothing)."""
    barcode = str(payload.get("barcode", "")).strip()
    if not barcode:
        raise HTTPException(422, "barcode is required")
    with SessionLocal() as db:
        b = db.scalar(select(Book).where(Book.isbn == barcode))
        if not b:
            raise HTTPException(404, "ISBN/barcode not found in catalogue")
        return {"found": True, "book_id": b.id, "title": b.title, "shelf_code": b.shelf_code,
                "availability": b.availability, "note": "Lookup only; no physical inventory status was changed."}
