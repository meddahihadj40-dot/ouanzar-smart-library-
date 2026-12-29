import sys
from pathlib import Path
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import seed_saida, seed_enrich, seed_enrich2, fix_heritage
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
    created = client.post("/api/v2/heritage", json={**body, "title_fr": "Fiche temporaire"}, headers=librarian).json()["id"]
    assert client.delete(f"/api/v2/heritage/{created}/image", headers=librarian).status_code == 200


def test_all_seeds_and_repair_remove_unverified_content(client):
    for script in (seed_saida, seed_enrich, seed_enrich2):
        assert script.main() == 0
    with db.SessionLocal() as s:
        for x in s.scalars(select(db.Heritage)):
            assert "Djebel Onk" not in (x.text_fr or "") and "جبل أونك" not in (x.text_ar or "")
            assert "101.3" not in (x.text_fr or "")
            assert "vigne" not in (x.text_fr or "") and "الكروم" not in (x.text_ar or "")
            assert x.credit == "مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة"
        assert not s.scalar(select(db.Heritage.id).where(db.Heritage.title_fr == "Les cadrans solaires de Saïda"))
        assert not s.scalar(select(db.Heritage.id).where(db.Heritage.title_fr == "Vestiges archéologiques et statuettes"))
        assert (ROOT / "web" / "heritage" / "1.jpg").is_file()


def test_repair_script_fixes_existing_database(client):
    for script in (seed_saida, seed_enrich, seed_enrich2):
        script.main()
    with db.SessionLocal() as s:
        s.add(db.Heritage(title_ar="الساعات الشمسية بسعيدة", title_fr="Les cadrans solaires de Saïda",
                          text_ar="نص", text_fr="Cadrans", credit=fix_heritage.FR_CREDIT))
        for x in s.scalars(select(db.Heritage)):
            if x.title_fr == "Économie et ressources":
                x.text_fr = "phosphate du Djebel Onk"
            if x.title_fr == "La radio régionale de Saïda":
                x.text_fr = "101.3 FM"
        s.commit()
    assert fix_heritage.main() == 0
    with db.SessionLocal() as s:
        for x in s.scalars(select(db.Heritage)):
            assert "Djebel Onk" not in (x.text_fr or "") and "101.3" not in (x.text_fr or "")
            assert x.credit != fix_heritage.FR_CREDIT
        assert not s.scalar(select(db.Heritage.id).where(db.Heritage.title_fr == "Les cadrans solaires de Saïda"))
