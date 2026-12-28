"""Catalogue import from Excel (.xlsx) or CSV, with Arabic, French or English column names."""
from __future__ import annotations
import csv, io, re
from fastapi import HTTPException

MAX_ROWS = 20_000
ALIASES = {
    "title": ["title", "titre", "titre du livre", "العنوان", "عنوان الكتاب", "اسم الكتاب"],
    "author": ["author", "auteur", "auteurs", "المؤلف", "الكاتب", "اسم المؤلف"],
    "isbn": ["isbn", "ردمك", "الرقم الدولي"],
    "subject": ["subject", "sujet", "matière", "discipline", "الموضوع", "التخصص"],
    "language": ["language", "langue", "اللغة"],
    "publisher": ["publisher", "éditeur", "maison d'édition", "الناشر", "دار النشر"],
    "publication_year": ["publication_year", "année", "année d'édition", "année de publication", "سنة النشر"],
    "shelf_code": ["shelf_code", "cote", "rayonnage", "الرمز", "رمز التصنيف", "الرف"],
    "availability": ["availability", "disponibilité", "état", "الحالة", "التوفر"],
    "section_code": ["section_code", "section", "rayon", "القسم", "الجناح"],
    "keywords": ["keywords", "mots-clés", "mots clés", "الكلمات المفتاحية"],
    "audience": ["audience", "public", "الفئة", "الجمهور"],
}


def _norm(s) -> str:
    s = str(s or "").strip().lower().replace("’", "'").replace("_", " ")
    s = re.sub("[أإآ]", "ا", re.sub("[\u064b-\u0652\u0640]", "", s))       # Arabic diacritics and hamza forms
    return re.sub(r"\s+", " ", s)


LOOKUP = {_norm(name): field for field, names in ALIASES.items() for name in names}


def _text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():          # Excel turns ISBN and years into numbers
        v = int(v)
    return str(v).strip()


def _xlsx(raw: bytes) -> list[list]:
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise HTTPException(503, "Excel support is not installed: run install_windows.bat again (openpyxl)")
    try:
        sheet = load_workbook(io.BytesIO(raw), read_only=True, data_only=True).worksheets[0]
        out = []
        for row in sheet.iter_rows(values_only=True):
            out.append(list(row))
            if len(out) > MAX_ROWS + 1:
                break
        return out
    except Exception:
        raise HTTPException(422, "Unreadable Excel file (.xlsx expected)")


def _csv(raw: bytes) -> list[list]:
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(422, "CSV must be UTF-8 (Excel: 'CSV UTF-8'), or send the .xlsx file")
    head = text.split("\n", 1)[0]
    return list(csv.reader(io.StringIO(text), delimiter=";" if head.count(";") > head.count(",") else ","))


def read_table(raw: bytes, filename: str) -> tuple[list[tuple[int, dict]], dict, list[str]]:
    """Returns (line number, values) rows, the recognised columns and the ignored ones."""
    table = _xlsx(raw) if raw[:2] == b"PK" or filename.lower().endswith(".xlsx") else _csv(raw)
    if not table:
        raise HTTPException(422, "empty file")
    if len(table) > MAX_ROWS + 1:
        raise HTTPException(413, f"too many rows ({MAX_ROWS} max)")
    columns, mapped, ignored = {}, {}, []
    for i, name in enumerate(table[0]):
        field = LOOKUP.get(_norm(name))
        if field and field not in mapped:
            columns[i], mapped[field] = field, _text(name)
        elif _text(name):
            ignored.append(_text(name))
    if "title" not in mapped:
        raise HTTPException(422, "missing 'title' column (title / titre / العنوان)")
    rows = []
    for line, row in enumerate(table[1:], start=2):
        values = {f: _text(row[i]) for i, f in columns.items() if i < len(row) and _text(row[i])}
        if values:
            rows.append((line, values))
    return rows, mapped, ignored


def template() -> bytes:
    """Empty Excel sheet with Arabic headers, ready to fill."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except ImportError:
        raise HTTPException(503, "Excel support is not installed: run install_windows.bat again (openpyxl)")
    wb = Workbook()
    ws = wb.active
    ws.title = "Catalogue"
    ws.sheet_view.rightToLeft = True
    heads = ["العنوان", "المؤلف", "ردمك", "الموضوع", "اللغة", "الناشر", "سنة النشر", "الرمز", "الحالة", "القسم", "الكلمات المفتاحية", "الفئة"]
    ws.append(heads)
    for i, cell in enumerate(ws[1]):
        cell.font = Font(bold=True)
        ws.column_dimensions[cell.column_letter].width = 30 if i < 2 else 18
    for row in ws["C2:C2000"]:
        row[0].number_format = "@"             # keep ISBN as text
    ws.freeze_panes = "A2"
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
