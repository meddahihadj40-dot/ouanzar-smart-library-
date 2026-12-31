"""Authentication, catalogue import, loans, analytics, backup, audit."""
from __future__ import annotations
import csv, io
from datetime import timedelta
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, Response
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from .. import config, demo, maintenance, importer
from ..agents.services import inventory_report, inventory_scan, pending_requests
from ..ai.providers import router as ai_router
from ..db import (AssistanceRequest, AuditLog, Book, BookRequest, Interaction, Loan, Reader, SessionLocal, Section,
                  Setting, User, now)
from ..robot.physical import physical
from ..robot.sim import simulator
from ..security import audit, hash_password, limit, make_token, require, verify_password
from .v1 import BookCreate, add_book

router = APIRouter(prefix="/api/v2")


class Login(BaseModel):
    username: str = Field(max_length=60)
    password: str = Field(max_length=200)


@router.post("/auth/login", dependencies=[Depends(limit("login", 8))])
def login(body: Login):
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.username == body.username, User.active.is_(True)))
        ok = bool(u) and verify_password(body.password, u.password_hash)
    audit(body.username, "login.ok" if ok else "login.failed")
    if not ok:
        raise HTTPException(401, "Invalid credentials")
    return {"token": make_token(u.username, u.role, 3600), "role": u.role}


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=60, pattern=r"^[\w.\-]+$")
    password: str = Field(min_length=10, max_length=200)
    role: str = Field(pattern="^(librarian|admin)$")


@router.post("/users")
def create_user(body: UserIn, p: dict = Depends(require("admin"))):
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.username == body.username)):
            raise HTTPException(409, "User exists")
        db.add(User(username=body.username, password_hash=hash_password(body.password), role=body.role))
        db.commit()
    audit(p["sub"], "user.create", f"{body.username}:{body.role}")
    return {"username": body.username, "role": body.role}


@router.post("/books/import")
async def import_books(file: UploadFile = File(...), preview: bool = False, p: dict = Depends(require("librarian"))):
    """Excel or CSV with a header row. Bad rows are reported, not guessed; books already present are skipped.
    With preview=true nothing is saved: the same report says what an import would do."""
    raw = await file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(413, "file too large (5 MB max)")
    rows, mapped, ignored = importer.read_table(raw, file.filename or "")
    added, skipped, errors, sample = 0, 0, [], []
    with SessionLocal() as db:
        sections = list(db.scalars(select(Section)))
        for n, clean in rows:
            wanted = clean.get("section_code", "").strip().lower()
            if wanted:                                   # accept the section's code or (part of) its name
                found = next((s.code for s in sections if wanted == s.code.lower()), None) or next(
                    (s.code for s in sections if wanted in [x.strip().lower() for x in s.name.split("/")]), None)
                if found:
                    clean["section_code"] = found
            try:
                book = BookCreate(**clean)
                if db.scalar(select(Book.id).where(Book.title == book.title, Book.author == book.author,
                                                   Book.shelf_code == book.shelf_code)):
                    skipped += 1
                    continue
                add_book(db, book)
                db.flush()
                added += 1
                if len(sample) < 5:
                    sample.append({"title": book.title, "author": book.author, "shelf_code": book.shelf_code})
            except ValidationError as e:
                errors.append({"line": n, "error": "invalid " + ", ".join(str(x["loc"][0]) for x in e.errors())})
            except HTTPException as e:
                errors.append({"line": n, "error": e.detail})
        if preview:
            db.rollback()
        else:
            db.commit()
    if not preview:
        audit(p["sub"], "books.import", f"added={added} skipped={skipped} errors={len(errors)}")
    return {"preview": preview, "added": added, "skipped": skipped, "errors": errors[:50], "error_count": len(errors),
            "columns": mapped, "ignored_columns": ignored, "sample": sample}


@router.get("/books/template.xlsx")
def import_template(p: dict = Depends(require("librarian"))):
    return Response(importer.template(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="modele_catalogue.xlsx"'})


class ReaderIn(BaseModel):
    card_code: str = Field(min_length=4, max_length=40, pattern=r"^[\w\-]+$")
    pin: str = Field(min_length=4, max_length=20)


@router.post("/readers")
def create_reader(body: ReaderIn, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        if db.scalar(select(Reader.id).where(Reader.card_code == body.card_code)):
            raise HTTPException(409, "Card exists")
        db.add(Reader(card_code=body.card_code, pin_hash=hash_password(body.pin)))
        db.commit()
    audit(p["sub"], "reader.create")
    return {"card_code": body.card_code, "history_consent": False}


class LoanIn(BaseModel):
    card_code: str = Field(max_length=40)
    book_id: int


@router.post("/loans")
def lend(body: LoanIn, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        r = db.scalar(select(Reader).where(Reader.card_code == body.card_code))
        b = db.get(Book, body.book_id)
        if not r or not b:
            raise HTTPException(404, "Reader or book not found")
        if db.scalar(select(Loan.id).where(Loan.book_id == b.id, Loan.returned_at.is_(None))):
            raise HTTPException(409, "Book already on loan")
        loan = Loan(reader_id=r.id, book_id=b.id,
                    due_at=now() + timedelta(days=max(1, config.env_int("LOAN_DAYS", 15))))
        db.add(loan); b.availability = "Emprunté"; db.commit()
        lid = loan.id
    audit(p["sub"], "loan.create", str(lid))
    return {"loan_id": lid, "due_at": loan.due_at.date().isoformat()}


@router.post("/loans/{loan_id}/return")
def give_back(loan_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        loan = db.get(Loan, loan_id)
        if not loan or loan.returned_at:
            raise HTTPException(404, "No active loan")
        loan.returned_at = now()
        db.get(Book, loan.book_id).availability = "Disponible"
        db.commit()
    audit(p["sub"], "loan.return", str(loan_id))
    return {"returned": True}


class ScanIn(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    shelf: str = Field(default="", max_length=80)


@router.post("/inventory/scan")
def scan(body: ScanIn, p: dict = Depends(require("librarian"))):
    return inventory_scan(body.code, body.shelf)


@router.get("/inventory/report")
def report(p: dict = Depends(require("librarian"))):
    return inventory_report()


@router.get("/assistance")
def assistance(p: dict = Depends(require("librarian"))):
    return {"items": pending_requests()}


@router.patch("/assistance/{item_id}")
def resolve(item_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        item = db.get(AssistanceRequest, item_id)
        if not item:
            raise HTTPException(404, "Not found")
        item.status = "done"
        db.commit()
    audit(p["sub"], "assistance.done", str(item_id))
    return {"id": item_id, "status": "done"}


@router.get("/admin/dashboard")
def dashboard(days: int = 30, p: dict = Depends(require("librarian"))):
    since = now() - timedelta(days=max(1, min(days, 365)))
    I = Interaction
    with SessionLocal() as db:
        def group(col, *where, top=10):
            q = select(col, func.count()).where(I.created_at >= since, *where).group_by(col).order_by(func.count().desc()).limit(top)
            return [{"label": a, "count": b} for a, b in db.execute(q).all()]
        requested = db.execute(select(Book.title, func.count()).join(BookRequest, BookRequest.book_id == Book.id)
                               .where(BookRequest.created_at >= since).group_by(Book.id).order_by(func.count().desc()).limit(10)).all()
        categories: dict[str, int] = {}
        from .. import catalog
        for (q,) in db.execute(select(I.query).where(I.created_at >= since, I.intent == "search")).all():
            hit = catalog.search(q, 1)
            name = hit[0]["section_name"] if hit and hit[0]["section_name"] else "?"
            categories[name] = categories.get(name, 0) + 1
        return {"days": days,
                "total": db.scalar(select(func.count()).select_from(I).where(I.created_at >= since)),
                "most_requested_books": [{"label": a, "count": b} for a, b in requested],
                "searched_categories": [{"label": k, "count": v} for k, v in sorted(categories.items(), key=lambda x: -x[1])],
                "frequent_questions": group(I.query, I.query != ""),
                "unanswered": group(I.query, I.answered.is_(False), I.query != "", top=20),
                "by_agent": group(I.agent), "by_provider": group(I.provider), "by_language": group(I.language),
                "books": db.scalar(select(func.count()).select_from(Book)),
                "pending_assistance": db.scalar(select(func.count()).select_from(AssistanceRequest).where(AssistanceRequest.status == "pending")),
                "ai": ai_router.status(), "robot_simulation": simulator.status()["stats"],
                "physical_robot": {"connected": physical.connected(), "enabled": physical.enabled()},
                "health": {"database": "ok", "disk_free_mb": maintenance.disk_free_mb()}}


@router.get("/admin/audit")
def audit_log(p: dict = Depends(require("admin"))):
    with SessionLocal() as db:
        rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(200))
        return {"items": [{"at": r.created_at.isoformat(), "actor": r.actor, "action": r.action, "target": r.target} for r in rows]}


@router.get("/admin/demo")
def demo_books(p: dict = Depends(require("admin"))):
    return {"books": demo.titles()}


@router.delete("/admin/demo")
def remove_demo_books(p: dict = Depends(require("admin"))):
    """Saves a copy of the database first, then removes the demonstration books only."""
    saved = None
    try:
        saved = maintenance.backup().name
    except RuntimeError:
        pass                                  # PostgreSQL: the built-in copy is SQLite only
    removed = demo.remove()
    audit(p["sub"], "demo.remove", f"{len(removed)} book(s), backup={saved}")
    return {"removed": removed, "backup": saved}


@router.post("/admin/backup")
def backup(p: dict = Depends(require("admin"))):
    try:
        path = maintenance.backup()
    except RuntimeError as e:
        raise HTTPException(501, str(e))
    audit(p["sub"], "backup", path.name)
    return {"file": path.name}


class OllamaModelIn(BaseModel):
    model: str = Field(default="", max_length=60, pattern=r"^$|^[\w.:-]{2,60}$")


def ollama_status() -> dict:
    local = ai_router.local
    available = local.healthy()
    return {"url": local.url, "configured": local.configured(), "available": available,
            "model": local.model or None, "installed": local.installed_models(),
            "hint": "" if available else "Installez Ollama (ollama.com) et lancez « ollama serve » sur ce PC."}


@router.get("/ollama")
def ollama_info(p: dict = Depends(require("librarian"))):
    return ollama_status()


@router.put("/ollama")
def ollama_select(body: OllamaModelIn, p: dict = Depends(require("librarian"))):
    model = body.model.strip()
    if model and model not in ollama_status()["installed"]:
        raise HTTPException(404, "Modèle Ollama non installé")
    with SessionLocal() as db:
        db.merge(Setting(key="ai.ollama_model", value=model))
        db.commit()
    ai_router._health = None
    audit(p["sub"], "ollama.select", model or "(désactivé)")
    return ollama_status()


@router.post("/ollama/pull")
def ollama_pull(body: OllamaModelIn, p: dict = Depends(require("admin"))):
    import shutil, subprocess
    model = body.model.strip()
    if not model:
        raise HTTPException(422, "Nom du modèle requis")
    exe = shutil.which("ollama")
    if not exe:
        raise HTTPException(503, "Ollama n'est pas installé sur ce serveur (ollama.com).")
    try:
        r = subprocess.run([exe, "pull", model], capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise HTTPException(503, f"Téléchargement impossible : {type(e).__name__}")
    if r.returncode:
        raise HTTPException(400, (r.stderr or r.stdout)[-300:])
    with SessionLocal() as db:
        db.merge(Setting(key="ai.ollama_model", value=model))
        db.commit()
    ai_router._health = None
    audit(p["sub"], "ollama.pull", model)
    return ollama_status()
