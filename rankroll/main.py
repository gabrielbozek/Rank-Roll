import os
import re
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, StrictInt
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import db
from .imports import parse_ranking
from .media import render_video
from .sources import checked_source
from .timeline import build_timeline, select_clip

ROOT = Path(__file__).resolve().parent
WORK = Path(os.getenv("RR_WORK", ROOT.parent / ".local")).resolve()
MEDIA = Path(os.getenv("RR_MEDIA", WORK / "media")).resolve()
EXPORTS = Path(os.getenv("RR_EXPORTS", WORK / "eksporty")).resolve()
WORK.mkdir(parents=True, exist_ok=True)
DATABASE = WORK / "rankroll.sqlite3"
db.initialize(DATABASE)
render_lock = Lock()
app = FastAPI(docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def local_only(request: Request, call_next):
    # Obca strona nie powinna uruchamiać eksportu ani podmieniać rankingu.
    if request.method == "POST" and request.headers.get("X-Rank-Roll") != "1":
        return JSONResponse({"detail": "Brak nagłówka aplikacji."}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(ValueError)
@app.exception_handler(OSError)
@app.exception_handler(sqlite3.Error)
async def input_error(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=400)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(ROOT / "index.html")


@app.get("/demo.csv")
def demo_csv() -> FileResponse:
    return FileResponse(ROOT / "demo.csv", filename="demo.csv")


@app.get("/api/state")
def state() -> dict:
    with closing(sqlite3.connect(DATABASE)) as connection:
        revision, clips = db.load(connection)
    return dict(revision=revision, clips=clips, total_ms=sum(c.duration_ms for c in clips),
                media=str(MEDIA), available=MEDIA.is_dir(), exports=str(EXPORTS))


@app.post("/api/import")
async def upload(request: Request) -> dict:
    data = await request.body()
    clips = await run_in_threadpool(parse_ranking, data, MEDIA)
    if data == (ROOT / "demo.csv").read_bytes():
        # Pierwsze otwarcie demo daje 12 s. Kolejny import przywraca ręczne wybory.
        clips = [select_clip(clip, 0, min((6 - clip.rank) * 1000, clip.source_duration_ms))
                 for clip in clips]
    db.activate(DATABASE, data, clips)
    return state()


class Snapshot(BaseModel):
    revision: str


class Edit(Snapshot):
    rank: StrictInt
    start_ms: StrictInt
    duration_ms: StrictInt


@app.post("/api/save")
def save(edit: Edit) -> dict:
    db.save(DATABASE, **edit.model_dump())
    return state()


@app.get("/api/source/{rank}")
def preview(rank: int, v: str) -> FileResponse:
    project = state()
    if project["revision"] != v:
        raise ValueError("Ranking zmienił się. Odśwież stronę.")
    for clip in project["clips"]:
        if clip.rank == rank:
            return FileResponse(checked_source(MEDIA, clip))
    raise ValueError("Nieznane miejsce.")


@app.post("/api/export")
def export(snapshot: Snapshot) -> dict:
    if not render_lock.acquire(blocking=False):
        raise ValueError("Eksport już trwa.")
    try:
        project = state()
        if snapshot.revision != project["revision"]:
            raise ValueError("Ranking zmienił się. Odśwież stronę.")
        clips = build_timeline(project["clips"])
        try:
            EXPORTS.mkdir(parents=True, exist_ok=True)
            free_bytes = shutil.disk_usage(EXPORTS).free
            # Rezerwa na wynik i pliki pośrednie przy ok. 8 Mb/s na strumień.
            if free_bytes < project["total_ms"] * 2000 + 10_000_000:
                raise ValueError("Za mało miejsca w RR_EXPORTS.")
            path = render_video(clips, MEDIA, EXPORTS)
        except OSError as error:
            raise ValueError(f"Sprawdź RR_EXPORTS i uprawnienia: {error}") from error
        return dict(name=path.name, size=path.stat().st_size, path=str(path))
    finally:
        render_lock.release()


@app.get("/files/{name}")
def result(name: str, download: bool = False) -> FileResponse:
    path = EXPORTS / name
    if not re.fullmatch(r"Ranking_[a-f0-9]{32}\.mp4", name) or not path.is_file() or path.is_symlink():
        raise ValueError("Brak filmu.")
    return FileResponse(path, filename=name if download else None)
