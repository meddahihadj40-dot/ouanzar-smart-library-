"""Camera analysis with OpenCV. Images are processed in memory and discarded.
There is deliberately no face detection or identification of any kind."""
from __future__ import annotations
import re
import cv2
import numpy as np
import zxingcpp
from . import config

MAX_BYTES = 4_000_000
MAX_PIXELS = 4096 * 3072


class VisionError(ValueError):
    pass


def decode_image(data: bytes) -> np.ndarray:
    if len(data) > MAX_BYTES:
        raise VisionError("image too large")
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None or img.shape[0] * img.shape[1] > MAX_PIXELS:
        raise VisionError("unreadable image")
    return img


def read_codes(img: np.ndarray) -> list[dict]:
    """zxing-cpp: OpenCV's barcode detector failed on several ordinary image scales."""
    found = zxingcpp.read_barcodes(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    return [{"type": r.format.name, "data": r.text[:200]} for r in found if r.text]


def analyze(data: bytes) -> dict:
    img = decode_image(data)
    codes = read_codes(img)
    shelves = [m.group(1) for c in codes if (m := re.fullmatch(r"SHELF:([\w\-]{1,40})", c["data"]))]
    return {"codes": codes, "shelves": shelves, "size": [img.shape[1], img.shape[0]]}


def motion(previous: bytes, current: bytes, threshold: float = 0.02) -> dict:
    """Anonymous presence cue: fraction of pixels that changed between two frames."""
    a, b = (cv2.GaussianBlur(cv2.resize(cv2.cvtColor(decode_image(x), cv2.COLOR_BGR2GRAY), (320, 240)), (9, 9), 0)
            for x in (previous, current))
    ratio = float(np.mean(cv2.absdiff(a, b) > 25))
    return {"motion_ratio": round(ratio, 4), "movement_detected": ratio > threshold,
            "note": "Motion cue only: not a person detector and not an obstacle sensor."}


def match_cover(data: bytes) -> dict:
    """ORB matching against data/covers/<book_id>.jpg supplied by the library."""
    orb = cv2.ORB_create(1000) if hasattr(cv2, "ORB_create") else cv2.ORB.create(1000)
    _, q = orb.detectAndCompute(cv2.cvtColor(decode_image(data), cv2.COLOR_BGR2GRAY), None)
    folder = config.data_dir() / "covers"
    refs = [p for p in folder.glob("*") if p.stem.isdigit() and p.suffix.lower() in (".jpg", ".jpeg", ".png")] if folder.exists() else []
    scores = []
    for p in refs:
        ref = cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_GRAYSCALE)   # Unicode-safe on Windows
        if ref is None or q is None:
            continue
        _, d = orb.detectAndCompute(ref, None)
        if d is None or len(d) < 2:
            continue
        pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(q, d, k=2)
        good = sum(1 for x in pairs if len(x) == 2 and x[0].distance < 0.75 * x[1].distance)
        scores.append((good, int(p.stem)))
    scores.sort(reverse=True)
    match = scores[0] if scores and scores[0][0] >= 25 and (len(scores) == 1 or scores[0][0] >= 1.5 * scores[1][0]) else None
    return {"references": len(refs), "book_id": match[1] if match else None, "good_matches": scores[0][0] if scores else 0}


def detect_objects(data: bytes) -> dict:
    """Optional: a YOLOv8-style ONNX model that the operator places at data/models/objects.onnx."""
    model = config.data_dir() / "models" / "objects.onnx"
    if not model.exists():
        return {"available": False, "reason": "no model installed at data/models/objects.onnx", "objects": []}
    net = cv2.dnn.readNetFromONNX(str(model))
    net.setInput(cv2.dnn.blobFromImage(decode_image(data), 1 / 255, (640, 640), swapRB=True))
    out = net.forward()[0].T
    boxes, confs, ids = [], [], []
    for row in out:
        cls = int(np.argmax(row[4:]))
        if row[4 + cls] > 0.45:
            cx, cy, w, h = row[:4]
            boxes.append([int(cx - w / 2), int(cy - h / 2), int(w), int(h)]); confs.append(float(row[4 + cls])); ids.append(cls)
    keep = np.array(cv2.dnn.NMSBoxes(boxes, confs, 0.45, 0.5)).flatten()
    return {"available": True, "objects": [{"class_id": ids[i], "confidence": round(confs[i], 2), "box": boxes[i]} for i in keep]}
