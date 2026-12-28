import cv2
import numpy as np
import zxingcpp


def test_suggestions_by_section_and_age(client):
    def titles(**q):
        return [b["title"] for b in client.get("/api/v2/recommend", params={"lang": "fr", **q}).json()["items"]]
    assert titles(section="CHD", age="6-8") == ["قصص للأطفال"]
    assert titles(section="HIS") == ["تاريخ الجزائر"]
    assert titles(section="HIS", age="6-8") == []          # an adult-section book is not offered to a young child
    assert titles(section="NOPE") == []


def test_book_qr_is_readable_text(client):
    book = client.get("/api/books/search", params={"q": "قصص"}).json()["items"][0]
    r = client.get(f"/api/v2/books/{book['id']}/qr.png")
    assert r.headers["content-type"] == "image/png"
    img = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_GRAYSCALE)
    text = zxingcpp.read_barcodes(img)[0].text
    assert book["title"] in text and book["shelf_code"] in text and "OUANZAR" in text
    assert client.get("/api/v2/books/999999/qr.png").status_code == 404
