"""Brain, AI status, recommendations, map, vision and reader endpoints."""
from __future__ import annotations
from datetime import datetime, time
from typing import Optional
import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from .. import config, libmap, quiz, recommend, vision
from ..agents.base import Context
from ..ai.providers import AIUnavailable, local_ai_mode, local_stt_url, router as ai_router
from ..brain import Brain
from ..db import AuditLog, Loan, Reader, SessionLocal
from ..security import audit, limit, make_token, principal, require, verify_password

router = APIRouter()
brain = Brain()


class Turn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    text: str = Field(max_length=1000)


class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    language: Optional[str] = Field(default=None, pattern="^(ar|fr|en)$")
    agent: Optional[str] = None
    params: dict = Field(default_factory=dict)
    history: list[Turn] = Field(default_factory=list, max_length=12)
    local_only: bool = False
    child_mode: bool = False


def context(p: dict, body: ChatIn) -> Context:
    role = p["role"] if p["role"] in ("librarian", "admin") else "visitor"
    return Context(role=role, actor=p["sub"], card_code=p["sub"] if p["role"] == "reader" else None,
                   private=body.local_only, history=[t.model_dump() for t in body.history])


@router.post("/api/v2/chat", dependencies=[Depends(limit("chat", 30))])
def chat(body: ChatIn, p: dict = Depends(principal)):
    try:
        return brain.handle(body.text, context(p, body), body.language, body.agent, body.params, body.child_mode)
    except KeyError:
        raise HTTPException(404, "Unknown agent")


@router.get("/api/v2/agents")
def agents():
    return {"items": [a.describe() for a in brain.agents.values()]}


@router.get("/api/v2/ai/status", dependencies=[Depends(limit("status", 30))])
def ai_status():
    return ai_router.status()


@router.post("/api/v2/ai/live-token", dependencies=[Depends(limit("token", 5))])
def live_token(p: dict = Depends(principal)):
    """Visitors open a voice session with a short-lived server token; the API key never leaves the server."""
    if local_ai_mode():
        raise HTTPException(403, "Mode local : l'assistant vocal Gemini est désactivé")
    cap = max(1, config.env_int("GEMINI_DAILY_LIMIT", 40))
    today = datetime.combine(datetime.now().date(), time.min)
    with SessionLocal() as db:
        used = db.scalar(select(func.count()).select_from(AuditLog)
                         .where(AuditLog.action == "ai.live_token", AuditLog.created_at >= today)) or 0
    if used >= cap:
        raise HTTPException(429, "Quota quotidien de l'assistant vocal atteint ; réessayez demain ou écrivez votre question.")
    try:
        r = ai_router.cloud.live_token()
    except AIUnavailable as e:
        raise HTTPException(503, str(e))
    audit(p["sub"], "ai.live_token")
    return r


@router.post("/api/v2/stt", dependencies=[Depends(limit("stt", 30))])
async def stt(audio: UploadFile = File(...), language: str = Query(default="ar", pattern="^(ar|fr|en)$")):
    """Local-only speech-to-text bridge; never forwards audio to a remote host."""
    url = local_stt_url()
    if not url:
        raise HTTPException(503, "Aucun moteur vocal local configuré (LOCAL_STT_URL)")
    data = await audio.read(4 * 1024 * 1024 + 1)
    if not data:
        raise HTTPException(422, "empty audio")
    if len(data) > 4 * 1024 * 1024:
        raise HTTPException(413, "audio too large")
    try:
        with httpx.Client(timeout=30, trust_env=False) as c:
            r = c.post(url, params={"language": language}, content=data,
                       headers={"Content-Type": audio.content_type or "audio/webm"})
        r.raise_for_status()
        text = str(r.json().get("text", "")).strip()
    except (httpx.HTTPError, ValueError) as e:
        raise HTTPException(503, f"moteur vocal local indisponible : {type(e).__name__}")
    if not text:
        raise HTTPException(422, "no transcript")
    return {"text": text[:1000], "language": language, "provider": "local"}


@router.get("/api/v2/recommend")
def recommendations(interest: list[str] = Query(default=[]), language: Optional[str] = None,
                    age: Optional[str] = None, lang: str = "ar", section: Optional[str] = Query(default=None, max_length=30),
                    p: dict = Depends(principal)):
    card = p["sub"] if p["role"] == "reader" else None
    return {"items": recommend.suggest(interest[:5], language, age, card, lang, section=section)}


@router.get("/api/v2/books/{book_id}/similar")
def similar(book_id: int, lang: str = "ar"):
    return {"items": recommend.similar(book_id, lang)}


@router.get("/api/v2/reading-path")
def path(topic: str = Query(min_length=2, max_length=100), lang: str = "ar"):
    return {"items": recommend.reading_path(topic, lang)}


@router.get("/api/v2/collections")
def collections():
    return {"items": recommend.collections()}


@router.get("/api/v2/kids/quiz")
def kids_quiz(age: str = "9-11", lang: str = Query(default="ar", pattern="^(ar|fr|en)$")):
    return {"age_group": quiz.age_group(age), "items": quiz.questions(age, lang),
            "challenge": quiz.challenge(age, lang), "game": quiz.game(lang)}


@router.get("/api/v2/map")
def map_data():
    return libmap.load().data


@router.get("/api/v2/map/route")
def map_route(section: str = Query(max_length=30), accessible: bool = False,
              start: Optional[str] = Query(default=None, max_length=30),
              x: Optional[int] = None, y: Optional[int] = None, floor: Optional[int] = None):
    lm = libmap.load()
    start_at = None
    try:
        if start:
            start_at = lm.point(start)
        elif x is not None and y is not None:
            start_at = (floor if floor is not None else 0, x, y)
        return lm.route_to(section, start=start_at, accessible=accessible)
    except libmap.RouteError as e:
        raise HTTPException(404, str(e))


async def read_upload(f: UploadFile) -> bytes:
    data = await f.read(vision.MAX_BYTES + 1)
    if len(data) > vision.MAX_BYTES:
        raise HTTPException(413, "image too large")
    return data


@router.post("/api/v2/vision/{task}", dependencies=[Depends(limit("vision", 120))])
async def see(task: str, image: UploadFile = File(...), previous: Optional[UploadFile] = File(default=None)):
    try:
        data = await read_upload(image)
        if task == "codes":
            return vision.analyze(data)
        if task == "cover":
            return vision.match_cover(data)
        if task == "objects":
            return vision.detect_objects(data)
        if task == "motion":
            if not previous:
                raise HTTPException(422, "previous frame required")
            return vision.motion(await read_upload(previous), data)
    except vision.VisionError as e:
        raise HTTPException(422, str(e))
    raise HTTPException(404, "unknown vision task")


class ReaderLogin(BaseModel):
    card_code: str = Field(max_length=40)
    pin: str = Field(max_length=20)


@router.post("/api/v2/reader/login", dependencies=[Depends(limit("login", 8))])
def reader_login(body: ReaderLogin):
    with SessionLocal() as db:
        r = db.scalar(select(Reader).where(Reader.card_code == body.card_code))
        if not r or not verify_password(body.pin, r.pin_hash):
            raise HTTPException(401, "Invalid card or PIN")
    return {"token": make_token(body.card_code, "reader", 900)}


@router.post("/api/v2/reader/consent")
def consent(history: bool, p: dict = Depends(principal)):
    if p["role"] != "reader":
        raise HTTPException(401, "Reader sign-in required")
    with SessionLocal() as db:
        r = db.scalar(select(Reader).where(Reader.card_code == p["sub"]))
        r.history_consent = history
        db.commit()
    audit("reader", "consent.history", str(history))
    return {"history_consent": history}
