import cv2
import numpy as np
import pytest
from app import db, libmap, quiz, recommend, vision
from app.robot.sim import Simulator


def add(**kw):
    with db.SessionLocal() as s:
        b = db.Book(section_id=2, **kw); s.add(b); s.commit()
        return b.id


def test_similar_books_are_explained():
    a = add(title="Histoire d'Alger", subject="histoire Algérie", author="Dupont", language="fr")
    r = recommend.similar(a, "fr")
    assert r and all(x["why"] for x in r) and r[0]["section_code"] == "HIS"
    assert recommend.suggest(["histoire"], "fr", lang="fr")[0]["title"] == "Histoire d'Alger"
    assert [x["step"] for x in recommend.reading_path("histoire")] == [1, 2]
    assert recommend.suggest(["astrophysique"]) == []
    assert len(recommend.collections()) == 5


def test_age_filter():
    assert [b["title"] for b in recommend.suggest(age="6-8")] == ["قصص للأطفال"]
    assert recommend.suggest(age="12-15") == []


@pytest.mark.parametrize("lang", ["ar", "fr", "en"])
@pytest.mark.parametrize("age", ["6-8", "9-11", "12-15"])
def test_quiz_bank(lang, age):
    q = quiz.questions(age, lang)
    assert len(q) == 3 and all(x["age_group"] == age and 0 <= x["answer_index"] < len(x["choices"]) for x in q)
    for ages, _, text in quiz.BANK:
        assert set(text) == {"ar", "fr", "en"}


def test_every_demo_section_is_reachable():
    m = libmap.load()
    for code in m.data["points"]:
        r = m.route_to(code, accessible=True)
        assert r["distance_m"] > 0 and r["demo_map"]
        for c in r["cells"]:
            assert m.grids[c["floor"]][c["y"]][c["x"]] not in "#s"


def test_accessible_route_uses_lift_not_stairs():
    m = libmap.LibraryMap({"home": {"floor": 0, "x": 0, "y": 0}, "points": {"UP": {"floor": 1, "x": 0, "y": 0}},
                           "floors": [{"id": 0, "grid": [".s..L"]}, {"id": 1, "grid": [".s..L"]}]})
    assert any(c["x"] == 1 and c["floor"] == 1 for c in m.route_to("UP")["cells"])
    acc = libmap.LibraryMap({**m.data, "floors": [{"id": 0, "grid": [".....", ".s..L"]}, {"id": 1, "grid": [".....", ".s..L"]}]})
    cells = acc.route_to("UP", accessible=True)["cells"]
    assert any(c["x"] == 4 for c in cells) and not any(c["x"] == 1 and c["y"] == 1 for c in cells)


class Clock:
    t = 0.0
    def __call__(self): return self.t


def test_simulator_travels_replans_and_stops():
    c = Clock(); s = Simulator(c)
    first = s.goto("HIS")
    assert first["accepted"] and first["simulated"] and first["physical_motion"] is False
    s.set_obstacle(0, first["route"][3]["x"], first["route"][3]["y"])
    c.t += 60
    st = s.status()
    assert st["state"] == "arrived" and st["stats"]["replans"] == 1 and st["battery_percent"] < 100
    s.goto("CHD"); c.t += 1; s.estop(); where = s.status()["position"]; c.t += 30
    assert s.status()["position"] == where and s.goto("LIT")["accepted"] is False
    s.estop_reset()
    assert s.goto("LIT")["accepted"]


def png(img):
    return cv2.imencode(".png", img)[1].tobytes()


def qr(text):
    img = cv2.QRCodeEncoder.create().encode(text)
    img = cv2.resize(img, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return png(cv2.copyMakeBorder(img, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255))


def ean13(code):
    L = ["0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011"]
    parity = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]
    R = ["".join("1" if b == "0" else "0" for b in x) for x in L]
    bits = "101" + "".join((L if p == "L" else [r[::-1] for r in R])[int(d)] for d, p in zip(code[1:7], parity[int(code[0])]))
    bits += "01010" + "".join(R[int(d)] for d in code[7:]) + "101"
    row = np.repeat([0 if b == "1" else 255 for b in bits], 4).astype(np.uint8)
    return png(cv2.copyMakeBorder(np.tile(row, (160, 1)), 40, 40, 60, 60, cv2.BORDER_CONSTANT, value=255))


def test_qr_shelf_and_barcode():
    assert vision.analyze(qr("SHELF:HIS-001"))["shelves"] == ["HIS-001"]
    original = cv2.imdecode(np.frombuffer(ean13("9782070612758"), np.uint8), 0)
    for scale in (0.75, 1, 1.5, 2):
        resized = cv2.resize(original, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        assert [c["data"] for c in vision.analyze(png(resized))["codes"]] == ["9782070612758"], scale


def test_cover_match_and_motion(isolated):
    rng = np.random.default_rng(1)
    def cover():
        img = np.full((420, 300), 255, np.uint8)
        for _ in range(90):
            x, y = rng.integers(0, 260), rng.integers(0, 380)
            cv2.rectangle(img, (int(x), int(y)), (int(x) + 35, int(y) + 30), int(rng.integers(0, 200)), -1)
        return img
    a, b = cover(), cover()
    (isolated / "covers").mkdir()
    cv2.imwrite(str(isolated / "covers" / "1.png"), a)
    cv2.imwrite(str(isolated / "covers" / "2.png"), b)
    rotated = cv2.warpAffine(a, cv2.getRotationMatrix2D((150, 210), 7, 0.95), (300, 420), borderValue=255)
    assert vision.match_cover(png(rotated))["book_id"] == 1
    assert vision.match_cover(png(np.full((300, 300), 128, np.uint8)))["book_id"] is None
    assert vision.motion(png(a), png(a))["movement_detected"] is False
    assert vision.motion(png(a), png(b))["movement_detected"] is True


def test_vision_api_rejects_bad_input(client):
    assert client.post("/api/v2/vision/codes", files={"image": ("a.jpg", b"nonsense")}).status_code == 422
    assert client.post("/api/v2/vision/faces", files={"image": ("a.png", qr("x"))}).status_code == 404
    assert client.post("/api/v2/vision/objects", files={"image": ("a.png", qr("x"))}).json()["available"] is False
