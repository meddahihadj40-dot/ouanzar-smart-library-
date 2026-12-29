import sys
from pathlib import Path
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import seed_saida
from app import db


def test_seed_uses_corrected_economy_text_and_repairs_old_row(client, librarian):
    assert seed_saida.main() == 0
    with db.SessionLocal() as s:
        row = s.scalar(select(db.Heritage).where(db.Heritage.title_fr == "Économie et ressources"))
        assert "Chaqu" not in row.text_fr and "Djebel Onk" not in row.text_fr and "جبل أونك" not in row.text_ar
        assert "بشوشاوة" in row.text_ar and "كالإسمنت والجير والحصى" in row.text_ar
        book = s.scalar(select(db.Book).where(db.Book.isbn == "SAIDA-20-004"))
        assert "Djebel Onk" not in book.subject and "phosphate" not in book.keywords
        row.text_fr = "Ancien texte avec phosphate du Djebel Onk"
        row.text_ar = "نص قديم يذكر فوسفات قرب جبل أونك"
        book.subject = "phosphate du Djebel Onk"
        s.commit()
    assert seed_saida.main() == 0
    with db.SessionLocal() as s:
        row = s.scalar(select(db.Heritage).where(db.Heritage.title_fr == "Économie et ressources"))
        assert "Djebel Onk" not in row.text_fr and "جبل أونك" not in row.text_ar
        book = s.scalar(select(db.Book).where(db.Book.isbn == "SAIDA-20-004"))
        assert "Djebel Onk" not in book.subject


def test_staff_can_edit_heritage_and_remove_photo(client, librarian):
    seed_saida.main()
    item = client.get("/api/v2/heritage").json()["items"][0]
    body = {"title_ar": item["title_ar"], "title_fr": item["title_fr"],
            "text_ar": "نص مصحح", "text_fr": "Corrected text", "credit": "مكتبة سعيدة"}
    assert client.put(f"/api/v2/heritage/{item['id']}", json=body).status_code in (401, 403)
    assert client.put(f"/api/v2/heritage/{item['id']}", json=body, headers=librarian).status_code == 200
    got = [x for x in client.get("/api/v2/heritage").json()["items"] if x["id"] == item["id"]][0]
    assert got["text_ar"] == "نص مصحح" and got["credit"] == "مكتبة سعيدة"
    assert client.delete(f"/api/v2/heritage/{item['id']}/image", headers=librarian).status_code == 200
