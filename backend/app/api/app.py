from __future__ import annotations
import asyncio, logging
from contextlib import asynccontextmanager
from logging.handlers import RotatingFileHandler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .. import config, db, maintenance
from ..robot.physical import physical
from . import v1, v2, admin, manage, robot, public, community

WEB = config.ROOT / "web"
VERSION = "2.20.0"


def setup_logging() -> None:
    root = logging.getLogger("slr1")
    if not root.handlers:
        root.setLevel(logging.INFO)
        try:
            (config.data_dir() / "logs").mkdir(exist_ok=True)
            h = RotatingFileHandler(config.data_dir() / "logs" / "slr1.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8")
            h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
            root.addHandler(h)
        except OSError:
            h = logging.StreamHandler()
            h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
            root.addHandler(h)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    db.init_db()
    maintenance.purge()

    async def beat():
        ticks = 0
        while True:
            await asyncio.sleep(0.4)
            ticks += 1
            try:
                await physical.heartbeat()
            except Exception:
                physical.disconnect()
            if ticks % 9000 == 0:        # about hourly
                maintenance.purge()

    task = asyncio.create_task(beat())
    yield
    task.cancel()


app = FastAPI(title="OUANZAR SMART LIBRARY ROBOT SL-R1 API", version=VERSION, lifespan=lifespan,
              description="Local-first smart library API. Robot movement is simulated unless a physical robot is validated.")
origins = [x.strip() for x in config.env("CORS_ORIGINS", "http://127.0.0.1:5500,http://localhost:5500").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                   allow_methods=["GET", "POST", "PATCH", "PUT", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def security_headers(request, call_next):
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "no-referrer"
    return r


@app.get("/health")
def health():
    return {"status": "ok", "service": "slr1-library-api", "version": VERSION}


for r in (v1.router, v2.router, admin.router, manage.router, robot.router, public.router, community.router):
    app.include_router(r)

app.mount("/web", StaticFiles(directory=WEB), name="web")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB / "index.html")


@app.get("/{name}", include_in_schema=False)
def asset(name: str):
    allowed = {"app.js": "text/javascript", "extra.js": "text/javascript", "app.css": "text/css", "kiosk.js": "text/javascript", "kiosk.css": "text/css", "fx.js": "text/javascript", "about.js": "text/javascript", "community.js": "text/javascript", "video.js": "text/javascript", "ouanzar.webp": "image/webp",
               "robot_head.webp": "image/webp", "robot_arm.webp": "image/webp", "robot_body.webp": "image/webp",
               "saida-hero.svg": "image/svg+xml", "video-hero.jpg": "image/jpeg"}
    if name not in allowed:
        from fastapi import HTTPException
        raise HTTPException(404)
    return FileResponse(WEB / name, media_type=allowed[name])
