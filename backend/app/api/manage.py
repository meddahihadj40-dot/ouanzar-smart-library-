"""V2.1 staff tools: catalogue editing, export, covers, loans follow-up, shelf labels, map editor."""
from __future__ import annotations
import csv, io, json, re, shutil
from typing import Optional
import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from .. import catalog, config, libmap, vision
from ..db import Book, Loan, Reader, Section, SessionLocal, now
from ..security import audit, require
from .v1 import BookCreate

router = APIRouter(prefix="/api/v2")


class BookUpdate(BaseModel):
    """Only the fields that are sent are changed. There is no delete: use availability 'Retiré'."""
    title: Optional[str] = Field(default=None, min_length=1, max_length=300)
    author: Optional[str] = Field(default=None, max_length=240)
    isbn: Optional[str] = Field(default=None, max_length=32)
    subject: Optional[str] = Field(default=None, max_length=300)
    language: Optional[str] = Field(default=None, max_length=40)
    shelf_code: Optional[str] = Field(default=None, max_length=80)
    availability: Optional[str] = Field(default=None, max_length=50)
    section_code: Optional[str] = Field(default=None, max_length=30)
    keywords: Optional[str] = Field(default=None, max_length=400)
    audience: Optional[str] = Field(default=None, pattern="^(all|6-8|9-11|12-15|adult)$")


@router.patch("/books/{book_id}")
def update_book(book_id: int, body: BookUpdate, p: dict = Depends(require("librarian"))):
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    with SessionLocal() as db:
        b = db.get(Book, book_id)
        if not b:
            raise HTTPException(404, "Book not found")
        code = changes.pop("section_code", None)
        if code:
            s = db.scalar(select(Section).where(Section.code.ilike(code)))
            if not s:
                raise HTTPException(404, "Section code not found")
            b.section_id = s.id
        if changes.get("isbn") and db.scalar(select(Book.id).where(Book.isbn == changes["isbn"], Book.id != book_id)):
            raise HTTPException(409, "ISBN already exists")
        for k, v in changes.items():
            setattr(b, k, v)
        db.commit()
    audit(p["sub"], "book.update", f"{book_id}:{','.join(changes)}{',section' if code else ''}")
    return catalog.get_book_full(book_id)


def _cell(value) -> str:
    """Neutralise spreadsheet formulas when the export is opened in Excel."""
    s = "" if value is None else str(value)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


@router.get("/books/export")
def export_csv(p: dict = Depends(require("librarian"))):
    columns = list(BookCreate.model_fields)
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(columns)
    for b in catalog.all_books():
        w.writerow([_cell(b.section.code if b.section else "") if c == "section_code" else _cell(getattr(b, c)) for c in columns])
    audit(p["sub"], "books.export")
    return Response(out.getvalue().encode("utf-8-sig"), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="catalogue.csv"'})


@router.post("/books/{book_id}/cover")
async def upload_cover(book_id: int, image: UploadFile = File(...), p: dict = Depends(require("librarian"))):
    if not catalog.get_book_full(book_id):
        raise HTTPException(404, "Book not found")
    data = await image.read(vision.MAX_BYTES + 1)
    try:
        img = vision.decode_image(data)
    except vision.VisionError as e:
        raise HTTPException(422, str(e))
    folder = config.data_dir() / "covers"
    folder.mkdir(exist_ok=True)
    cv2.imencode(".jpg", img)[1].tofile(str(folder / f"{book_id}.jpg"))     # re-encoded, Unicode-safe
    audit(p["sub"], "book.cover", str(book_id))
    return {"book_id": book_id, "saved": True}


@router.get("/loans/active")
def active_loans(p: dict = Depends(require("librarian"))):
    with SessionLocal() as db:
        rows = db.execute(select(Loan, Book, Reader).join(Book, Book.id == Loan.book_id).join(Reader, Reader.id == Loan.reader_id)
                          .where(Loan.returned_at.is_(None)).order_by(Loan.due_at)).all()
        items = [{"loan_id": l.id, "title": b.title, "card_code": r.card_code,
                  "due_at": l.due_at.date().isoformat() if l.due_at else None,
                  "overdue": bool(l.due_at and l.due_at < now())} for l, b, r in rows]
    return {"items": items, "overdue": sum(i["overdue"] for i in items)}


@router.get("/labels/shelves.png")
def shelf_labels(p: dict = Depends(require("librarian"))):
    """One printable sheet with a QR label (SHELF:<code>) per shelf code of the catalogue."""
    codes = sorted({b.shelf_code for b in catalog.all_books() if re.fullmatch(r"[\w\-]{1,40}", b.shelf_code or "")})
    if not codes:
        raise HTTPException(404, "No printable shelf code")
    tiles = []
    for code in codes[:120]:
        qr = cv2.QRCodeEncoder.create().encode(f"SHELF:{code}")
        tile = np.full((320, 300), 255, np.uint8)
        tile[20:280, 20:280] = cv2.resize(qr, (260, 260), interpolation=cv2.INTER_NEAREST)
        label = code if code.isascii() else ""          # OpenCV cannot draw Arabic text
        cv2.putText(tile, label, (30, 308), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
        tiles.append(tile)
    tiles += [np.full((320, 300), 255, np.uint8)] * (-len(tiles) % 4)
    sheet = np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])
    return Response(cv2.imencode(".png", sheet)[1].tobytes(), media_type="image/png")


class Floor(BaseModel):
    id: int
    name: str = Field(max_length=80)
    grid: list[str] = Field(min_length=3, max_length=60)


class Point(BaseModel):
    floor: int
    x: int = Field(ge=0)
    y: int = Field(ge=0)


class MapIn(BaseModel):
    cell_m: float = Field(gt=0, le=5)
    floors: list[Floor] = Field(min_length=1, max_length=6)
    home: Point
    points: dict[str, Point]


@router.put("/map")
def save_map(body: MapIn, p: dict = Depends(require("admin"))):
    data = body.model_dump()
    for f in data["floors"]:
        width = len(f["grid"][0])
        if not 3 <= width <= 80 or any(len(r) != width or set(r) - set("#.sL") for r in f["grid"]):
            raise HTTPException(422, f"floor {f['id']}: rows must have equal width and use only # . s L")
    if len({f["id"] for f in data["floors"]}) != len(data["floors"]):
        raise HTTPException(422, "duplicate floor id")
    m = libmap.LibraryMap(data)
    h = (body.home.floor, body.home.x, body.home.y)
    if h[0] not in m.grids or not m.free(*h, False):
        raise HTTPException(422, "the starting point is inside a wall")
    unreachable, not_accessible = [], []
    for code, pt in body.points.items():
        goal = (pt.floor, pt.x, pt.y)
        for accessible, bucket in ((False, unreachable), (True, not_accessible)):
            try:
                if pt.floor not in m.grids:
                    raise libmap.RouteError("unknown floor")
                m.path(h, goal, accessible)
            except libmap.RouteError:
                bucket.append(code)
    if unreachable:
        raise HTTPException(422, "unreachable: " + ", ".join(unreachable))
    target = config.data_dir() / "library_map.json"
    if target.exists():
        shutil.copy2(target, config.data_dir() / f"library_map.{now():%Y%m%d%H%M%S}.bak.json")
    target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    from ..robot.sim import simulator
    simulator.reset()
    audit(p["sub"], "map.save")
    return {"saved": True, "not_accessible": not_accessible}
