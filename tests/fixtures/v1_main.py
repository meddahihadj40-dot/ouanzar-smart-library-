from __future__ import annotations
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Integer, Text, Boolean, DateTime, ForeignKey, or_, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(DATA_DIR / 'slr1.db').as_posix()}")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase): pass

class Section(Base):
    __tablename__ = "sections"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    location: Mapped[str] = mapped_column(String(240), default="À préciser")
    books: Mapped[list["Book"]] = relationship(back_populates="section")

class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    isbn: Mapped[Optional[str]] = mapped_column(String(32), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    author: Mapped[str] = mapped_column(String(240), default="Auteur inconnu", index=True)
    subject: Mapped[str] = mapped_column(String(300), default="")
    language: Mapped[str] = mapped_column(String(40), default="ar")
    publisher: Mapped[str] = mapped_column(String(200), default="")
    publication_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    shelf_code: Mapped[str] = mapped_column(String(80), default="À définir")
    availability: Mapped[str] = mapped_column(String(50), default="À vérifier")
    section_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sections.id"), nullable=True)
    section: Mapped[Optional[Section]] = relationship(back_populates="books")

class AssistanceRequest(Base):
    __tablename__ = "assistance_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class RobotRequest(Base):
    __tablename__ = "robot_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    section: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(40), default="simulated_only")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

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

class AssistanceIn(BaseModel): reason: str = Field(min_length=2, max_length=1000)
class NavigationIn(BaseModel): section: str = Field(min_length=1, max_length=160)

app = FastAPI(title="OUANZAR SMART LIBRARY ROBOT SL-R1 API", version="1.0.0", description="Local-first library catalogue API for the OUANZAR assistant.")
origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in origins], allow_credentials=False, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(Section.id).limit(1)) is None:
            sections = [
                Section(code="GEN", name="المراجع العامة / Références générales", location="Salle principale – rayon A"),
                Section(code="HIS", name="التاريخ / Histoire", location="Salle principale – rayon B"),
                Section(code="LIT", name="الأدب / Littérature", location="Salle principale – rayon C"),
                Section(code="CHD", name="الأطفال / Jeunesse", location="Espace jeunesse"),
                Section(code="SCI", name="العلوم / Sciences", location="Salle principale – rayon D"),
            ]
            db.add_all(sections); db.flush()
            demo_books = [
                Book(isbn="9780000000001", title="تاريخ الجزائر", author="عينة تجريبية", subject="تاريخ الجزائر", language="ar", publisher="بيانات تجريبية", shelf_code="HIS-001", availability="À vérifier", section_id=sections[1].id),
                Book(isbn="9780000000002", title="مدخل إلى الأدب العربي", author="عينة تجريبية", subject="الأدب العربي", language="ar", publisher="بيانات تجريبية", shelf_code="LIT-001", availability="À vérifier", section_id=sections[2].id),
                Book(isbn="9780000000003", title="Initiation aux sciences", author="Exemple de démonstration", subject="Sciences", language="fr", publisher="Données de démonstration", shelf_code="SCI-001", availability="À vérifier", section_id=sections[4].id),
                Book(isbn="9780000000004", title="قصص للأطفال", author="عينة تجريبية", subject="أدب الطفل", language="ar", publisher="بيانات تجريبية", shelf_code="CHD-001", availability="À vérifier", section_id=sections[3].id),
            ]
            db.add_all(demo_books)
        db.commit()

@app.get("/health")
def health(): return {"status": "ok", "service": "slr1-library-api", "version": "1.0.0"}

@app.get("/api/library/info")
def library_info():
    return {
        "name": os.getenv("LIBRARY_NAME", "SMART LIBRARY – Bibliothèque de démonstration"),
        "address": os.getenv("LIBRARY_ADDRESS", "Adresse à renseigner par l'établissement"),
        "opening_hours": os.getenv("LIBRARY_HOURS", "Horaires à renseigner par l'établissement"),
        "phone": os.getenv("LIBRARY_PHONE", "À renseigner"),
        "services": os.getenv("LIBRARY_SERVICES", "Consultation, recherche documentaire, activités culturelles"),
        "notice": "Les informations par défaut sont des exemples et doivent être remplacées par les informations officielles."
    }

@app.get("/api/library/sections")
def list_sections():
    with SessionLocal() as db:
        rows = db.scalars(select(Section).order_by(Section.name)).all()
        return {"items": [{"id": x.id, "code": x.code, "name": x.name, "location": x.location} for x in rows]}

@app.get("/api/books/search")
def search_books(q: str = Query(default="", max_length=200), limit: int = Query(default=20, ge=1, le=100)):
    with SessionLocal() as db:
        stmt = select(Book).outerjoin(Section)
        if q.strip():
            term = f"%{q.strip()}%"
            stmt = stmt.where(or_(Book.title.ilike(term), Book.author.ilike(term), Book.subject.ilike(term), Book.isbn.ilike(term), Book.shelf_code.ilike(term), Section.name.ilike(term)))
        rows = db.scalars(stmt.order_by(Book.title).limit(limit)).all()
        return {"count": len(rows), "items": [{"id": str(b.id), "isbn": b.isbn, "title": b.title, "author": b.author, "subject": b.subject, "language": b.language, "publisher": b.publisher, "publication_year": b.publication_year, "shelf_code": b.shelf_code, "availability": b.availability, "section_code": b.section.code if b.section else None, "section_name": b.section.name if b.section else None} for b in rows]}

@app.post("/api/books")
def create_book(payload: BookCreate):
    with SessionLocal() as db:
        section_id = None
        if payload.section_code:
            section = db.scalar(select(Section).where(Section.code.ilike(payload.section_code)))
            if not section: raise HTTPException(404, "Section code not found")
            section_id = section.id
        if payload.isbn and db.scalar(select(Book.id).where(Book.isbn == payload.isbn)):
            raise HTTPException(409, "ISBN already exists")
        book = Book(isbn=payload.isbn, title=payload.title, author=payload.author, subject=payload.subject,
                    language=payload.language, publisher=payload.publisher, publication_year=payload.publication_year,
                    shelf_code=payload.shelf_code, availability=payload.availability, section_id=section_id)
        db.add(book); db.commit(); db.refresh(book)
        return {"id": str(book.id), "title": book.title, "isbn": book.isbn, "section_code": book.section.code if book.section else None}

@app.get("/api/books/{book_id}/location")
def book_location(book_id: str):
    if not book_id.isdigit(): raise HTTPException(400, "book_id must be a numeric catalogue ID")
    with SessionLocal() as db:
        b = db.get(Book, int(book_id))
        if not b: raise HTTPException(404, "Book not found")
        return {"book_id": str(b.id), "title": b.title, "section": b.section.name if b.section else "Non classé", "section_code": b.section.code if b.section else None, "location": b.section.location if b.section else "Emplacement à vérifier", "shelf_code": b.shelf_code, "availability": b.availability, "note": "La disponibilité et l'emplacement doivent être confirmés sur place."}

@app.get("/api/quiz/sample")
def quiz_sample(age_group: str = "general"):
    questions = {
        "children": {"question": "ما عاصمة الجزائر؟", "choices": ["الجزائر", "وهران", "قسنطينة"], "answer_index": 0},
        "teens": {"question": "في أي قارة تقع الجزائر؟", "choices": ["إفريقيا", "آسيا", "أوروبا"], "answer_index": 0},
        "adults": {"question": "ما اسم الوثيقة التي تسجل بيانات الكتاب في الفهرس؟", "choices": ["التسجيلة الببليوغرافية", "بطاقة الإعارة", "سجل الحضور"], "answer_index": 0},
        "general": {"question": "ما عاصمة الجزائر؟", "choices": ["الجزائر", "وهران", "قسنطينة"], "answer_index": 0}
    }
    return {"age_group": age_group, "item": questions.get(age_group, questions["general"]), "demo": True}

@app.post("/api/assistance/request")
def request_assistance(payload: AssistanceIn):
    with SessionLocal() as db:
        item = AssistanceRequest(reason=payload.reason)
        db.add(item); db.commit(); db.refresh(item)
        return {"request_id": item.id, "status": item.status, "message": "La demande est enregistrée. Le personnel doit consulter le tableau de suivi ou la base de données."}

@app.post("/api/robot/navigate")
def request_navigation(payload: NavigationIn):
    with SessionLocal() as db:
        section = db.scalar(select(Section).where(or_(Section.code.ilike(payload.section), Section.name.ilike(payload.section))))
        if not section:
            raise HTTPException(404, "Section inconnue. Consultez /api/library/sections.")
        item = RobotRequest(section=section.name, status="simulated_only")
        db.add(item); db.commit(); db.refresh(item)
        return {"request_id": item.id, "requested_section": section.name, "location": section.location, "status": "simulated_only", "physical_motion": False, "message": "Demande enregistrée uniquement. Aucun robot physique n'est connecté dans SL-R1 V1."}

@app.post("/api/inventory/scan")
def inventory_scan(payload: dict):
    barcode = str(payload.get("barcode", "")).strip()
    if not barcode: raise HTTPException(422, "barcode is required")
    with SessionLocal() as db:
        b = db.scalar(select(Book).where(Book.isbn == barcode))
        if not b: raise HTTPException(404, "ISBN/barcode not found in catalogue")
        return {"found": True, "book_id": b.id, "title": b.title, "shelf_code": b.shelf_code, "availability": b.availability, "note": "Prototype lookup only; no physical inventory status was changed."}

