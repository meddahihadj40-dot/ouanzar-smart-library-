import cv2


def test_kiosk_vision_chain_reads_shelf_and_book_codes(client):
    qr = cv2.QRCodeEncoder.create().encode("SHELF:HIS-001")
    _, jpg = cv2.imencode(".jpg", cv2.resize(cv2.copyMakeBorder(qr, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST))
    r = client.post("/api/v2/vision/codes", files={"image": ("frame.jpg", jpg.tobytes(), "image/jpeg")})
    assert r.status_code == 200 and r.json()["shelves"] == ["HIS-001"]

    isbn = client.get("/api/books/search").json()["items"][0]["isbn"]
    qr = cv2.QRCodeEncoder.create().encode(isbn)
    _, jpg = cv2.imencode(".jpg", cv2.resize(cv2.copyMakeBorder(qr, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255), None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST))
    r = client.post("/api/v2/vision/codes", files={"image": ("frame.jpg", jpg.tobytes(), "image/jpeg")})
    assert r.json()["codes"][0]["data"] == isbn
    found = client.get("/api/v2/scan", params={"code": isbn})
    assert found.status_code == 200 and found.json()["book"]["title"]
