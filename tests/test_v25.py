import io
from openpyxl import Workbook, load_workbook


def xlsx(*rows):
    wb = Workbook()
    for r in rows:
        wb.active.append(list(r))
    out = io.BytesIO(); wb.save(out)
    return out.getvalue()


def send(client, headers, data, name="livres.xlsx", preview=False):
    return client.post(f"/api/v2/books/import?preview={str(preview).lower()}", files={"file": (name, data)}, headers=headers)


def test_arabic_excel_preview_then_import_then_no_duplicates(client, librarian):
    data = xlsx(["العنوان", "المؤلِّف", "ردمك", "سنة النشر", "الرمز", "القسم", "ملاحظة"],
                ["كتاب تجريبي أول", "مؤلف تجريبي", 9789961000013.0, 2020.0, "T-1", "التاريخ", "x"],
                [None, "بدون عنوان", None, None, None, None, None],
                [None] * 7)
    before = client.get("/api/books/search", params={"q": "تجريبي"}).json()
    p = send(client, librarian, data, preview=True).json()
    assert (p["added"], p["error_count"], p["ignored_columns"]) == (1, 1, ["ملاحظة"])
    assert client.get("/api/books/search", params={"q": "تجريبي"}).json() == before      # nothing saved
    done = send(client, librarian, data).json()
    assert done["added"] == 1 and done["errors"][0]["line"] == 3
    found = client.get("/api/books/search", params={"q": "كتاب تجريبي أول"}).json()
    assert "9789961000013" in str(found) and "HIS" in str(found)
    again = send(client, librarian, data).json()
    assert (again["added"], again["skipped"] + again["error_count"]) == (0, 2)


def test_old_csv_still_works_and_template_is_importable(client, librarian):
    assert send(client, librarian, "title;author\nEssai CSV;X\n".encode(), "a.csv").json()["added"] == 1
    assert send(client, librarian, "author\nX\n".encode(), "a.csv").status_code == 422
    assert client.get("/api/v2/books/template.xlsx").status_code in (401, 403)
    t = client.get("/api/v2/books/template.xlsx", headers=librarian).content
    assert load_workbook(io.BytesIO(t)).active["A1"].value == "العنوان"
    assert send(client, librarian, t).json()["added"] == 0
