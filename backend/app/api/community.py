"""V2.20: barcode lookup, book wishes, activity registration and the local heritage corner."""
from __future__ import annotations
from datetime import date
from typing import Optional
import cv2
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, func, select
from .. import config, vision
from ..db import Activity, Book, BookRequest, Heritage, Registration, SessionLocal, Wish
from ..security import audit, limit, require

router = APIRouter(prefix="/api/v2")


def _code(value: str) -> str:
    return "".join(c for c in value.upper() if c.isalnum())


# ---- barcode scanner -------------------------------------------------------
@router.get("/scan", dependencies=[Depends(limit("scan", 60))])
def scan(code: str = Query(min_length=4, max_length=40)):
    wanted = _code(code)
    with SessionLocal() as db:
        books = list(db.scalars(select(Book)))
        book = next((b for b in books if b.isbn and _code(b.isbn) == wanted), None)
        if not book:
            raise HTTPException(404, "No book with this code")
        row = lambda b: {"id": b.id, "title": b.title, "author": b.author, "shelf_code": b.shelf_code,
                         "availability": b.availability, "section_code": b.section.code if b.section else None}
        near = [b for b in books if b.id != book.id and b.section_id and b.section_id == book.section_id]
        near.sort(key=lambda b: (b.author != book.author, b.availability != "Disponible", b.id))
        return {"book": row(book), "similar": [row(b) for b in near[:3]]}


# ---- "I did not find my book" (no personal data) ---------------------------
class WishIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    author: str = Field(default="", max_length=120)


@router.post("/wishes", status_code=201, dependencies=[Depends(limit("wish", 5))])
def add_wish(body: WishIn):
    title, author = " ".join(body.title.split()), " ".join(body.author.split())
    if len(title) < 2:
        raise HTTPException(422, "title is required")
    key = title.casefold()[:200]
    with SessionLocal() as db:
        w = db.scalar(select(Wish).where(Wish.key == key))
        if w:
            w.count += 1
            w.author = w.author or author
        elif db.scalar(select(func.count()).select_from(Wish)) >= 1000:
            raise HTTPException(429, "The list is full, please ask the librarian")
        else:
            db.add(Wish(key=key, title=title, author=author, count=1))
        db.commit()
    return {"saved": True}


@router.get("/wishes")
def wishes(p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        rows = db.scalars(select(Wish).order_by(Wish.count.desc(), Wish.id).limit(200))
        return {"items": [{"id": w.id, "title": w.title, "author": w.author, "count": w.count} for w in rows]}


@router.delete("/wishes/{item_id}")
def drop_wish(item_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        db.execute(delete(Wish).where(Wish.id == item_id)); db.commit()
    return {"deleted": item_id}


# ---- activities and registrations ------------------------------------------
class ActivityIn(BaseModel):
    title_ar: str = Field(default="", max_length=200)
    title_fr: str = Field(default="", max_length=200)
    day: date
    time: str = Field(default="", max_length=40)
    capacity: int = Field(ge=1, le=500)

    @model_validator(mode="after")
    def check(self):
        if not (self.title_ar.strip() or self.title_fr.strip()):
            raise ValueError("A title in Arabic or French is required")
        return self


class RegisterIn(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    contact: str = Field(min_length=4, max_length=40)     # phone number or reader card


def _taken(db, activity_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Registration).where(Registration.activity_id == activity_id))


def _activity(db, a: Activity) -> dict:
    return {"id": a.id, "title_ar": a.title_ar, "title_fr": a.title_fr, "day": a.day.isoformat(), "time": a.time,
            "capacity": a.capacity, "places_left": max(0, a.capacity - _taken(db, a.id))}


@router.get("/activities")
def activities():
    with SessionLocal() as db:
        rows = db.scalars(select(Activity).where(Activity.day >= date.today()).order_by(Activity.day, Activity.id).limit(30))
        return {"items": [_activity(db, a) for a in rows]}


@router.post("/activities", status_code=201)
def add_activity(body: ActivityIn, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        a = Activity(title_ar=body.title_ar.strip(), title_fr=body.title_fr.strip(), day=body.day,
                     time=body.time.strip(), capacity=body.capacity)
        db.add(a); db.commit()
        out = _activity(db, a)
    audit(p["sub"], "activity.create", str(out["id"]))
    return out


@router.delete("/activities/{item_id}")
def drop_activity(item_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        db.execute(delete(Registration).where(Registration.activity_id == item_id))
        db.execute(delete(Activity).where(Activity.id == item_id)); db.commit()
    audit(p["sub"], "activity.delete", str(item_id))
    return {"deleted": item_id}


@router.post("/activities/{item_id}/register", status_code=201, dependencies=[Depends(limit("register", 5))])
def register(item_id: int, body: RegisterIn):
    name, contact = " ".join(body.name.split()), _code(body.contact)
    if len(name) < 3 or len(contact) < 4:
        raise HTTPException(422, "name and contact are required")
    with SessionLocal() as db:
        a = db.get(Activity, item_id)
        if not a or a.day < date.today():
            raise HTTPException(404, "Activity not found")
        if db.scalar(select(Registration.id).where(Registration.activity_id == item_id,
                                                   Registration.contact == contact, Registration.name == name)):
            raise HTTPException(409, "Already registered")
        if _taken(db, item_id) >= a.capacity:
            raise HTTPException(409, "No places left")
        db.add(Registration(activity_id=item_id, name=name, contact=contact)); db.commit()
        return {"saved": True, "places_left": a.capacity - _taken(db, item_id)}


@router.get("/activities/{item_id}/registrations")
def registrations(item_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        rows = db.scalars(select(Registration).where(Registration.activity_id == item_id).order_by(Registration.id))
        return {"items": [{"id": r.id, "name": r.name, "contact": r.contact} for r in rows]}


@router.delete("/registrations/{item_id}")
def drop_registration(item_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        db.execute(delete(Registration).where(Registration.id == item_id)); db.commit()
    audit(p["sub"], "registration.delete", str(item_id))
    return {"deleted": item_id}


# ---- book reservation queue (anonymous, no personal data) ------------------
@router.get("/books/{book_id}/reservations")
def reservations(book_id: int):
    with SessionLocal() as db:
        if not db.get(Book, book_id):
            raise HTTPException(404, "Book not found")
        n = db.scalar(select(func.count()).select_from(BookRequest).where(BookRequest.book_id == book_id))
    return {"book_id": book_id, "waiting": n}


@router.post("/books/{book_id}/reserve", status_code=201, dependencies=[Depends(limit("reserve", 8))])
def reserve_book(book_id: int):
    with SessionLocal() as db:
        b = db.get(Book, book_id)
        if not b:
            raise HTTPException(404, "Book not found")
        db.add(BookRequest(book_id=book_id))
        db.commit()
        n = db.scalar(select(func.count()).select_from(BookRequest).where(BookRequest.book_id == book_id))
    return {"saved": True, "book_id": book_id, "waiting": n}


# ---- heritage corner: written by the library, nothing is pre-filled --------
class HeritageIn(BaseModel):
    title_ar: str = Field(min_length=2, max_length=200)
    title_fr: str = Field(default="", max_length=200)
    text_ar: str = Field(min_length=2, max_length=4000)
    text_fr: str = Field(default="", max_length=4000)
    credit: str = Field(default="", max_length=200)


def _picture(item_id: int):
    uploaded = config.data_dir() / "heritage" / f"{item_id}.jpg"
    if uploaded.is_file():
        return uploaded
    return config.ROOT / "web" / "heritage" / f"{item_id}.jpg"


@router.get("/heritage")
def heritage():
    with SessionLocal() as db:
        rows = db.scalars(select(Heritage).order_by(Heritage.id).limit(100))
        return {"items": [{"id": x.id, "title_ar": x.title_ar, "title_fr": x.title_fr, "text_ar": x.text_ar,
                           "text_fr": x.text_fr, "credit": x.credit, "image": _picture(x.id).is_file()} for x in rows]}


@router.post("/heritage", status_code=201)
def add_heritage(body: HeritageIn, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        x = Heritage(**{k: v.strip() for k, v in body.model_dump().items()})
        db.add(x); db.commit()
        new_id = x.id
    (config.data_dir() / "heritage" / f"{new_id}.jpg").unlink(missing_ok=True)
    audit(p["sub"], "heritage.create", str(new_id))
    return {"id": new_id}


@router.put("/heritage/{item_id}")
def update_heritage(item_id: int, body: HeritageIn, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        x = db.get(Heritage, item_id)
        if not x:
            raise HTTPException(404, "Entry not found")
        for k, v in body.model_dump().items():
            setattr(x, k, v.strip())
        db.commit()
    audit(p["sub"], "heritage.update", str(item_id))
    return {"id": item_id}


@router.delete("/heritage/{item_id}/image")
def drop_heritage_image(item_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        if not db.get(Heritage, item_id):
            raise HTTPException(404, "Entry not found")
    (config.data_dir() / "heritage" / f"{item_id}.jpg").unlink(missing_ok=True)
    audit(p["sub"], "heritage.image_delete", str(item_id))
    return {"deleted": item_id}


@router.post("/heritage/{item_id}/image")
async def heritage_image(item_id: int, image: UploadFile = File(...), p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        if not db.get(Heritage, item_id):
            raise HTTPException(404, "Entry not found")
    try:
        img = vision.decode_image(await image.read(vision.MAX_BYTES + 1))
    except vision.VisionError as e:
        raise HTTPException(422, str(e))
    out = config.data_dir() / "heritage" / f"{item_id}.jpg"
    out.parent.mkdir(exist_ok=True)
    cv2.imencode(".jpg", img)[1].tofile(str(out))
    return {"saved": True}


@router.get("/heritage/{item_id}/image")
def heritage_picture(item_id: int):
    if not _picture(item_id).is_file():
        raise HTTPException(404, "No picture")
    return FileResponse(_picture(item_id), media_type="image/jpeg")


@router.delete("/heritage/{item_id}")
def drop_heritage(item_id: int, p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        db.execute(delete(Heritage).where(Heritage.id == item_id)); db.commit()
    (config.data_dir() / "heritage" / f"{item_id}.jpg").unlink(missing_ok=True)
    audit(p["sub"], "heritage.delete", str(item_id))
    return {"deleted": item_id}
