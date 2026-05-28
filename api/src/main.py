import os
import aiosqlite
from datetime import datetime, timezone
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

INDUSTRIAL_DB = os.environ.get("INDUSTRIAL_DB_PATH", "/data/industrial/industrial.db")
SCHEDULE_DB   = os.environ.get("SCHEDULE_DB_PATH",   "/data/schedule/schedule.db")

app: FastAPI = FastAPI(
    title="Anzeigeknecht",
    description="Die API für den Prozessmonitor",
    version="0.1.0",
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def _fmt(rows: list) -> list[dict]:
    result = []
    for r in rows:
        d = dict(r)
        d["time"] = datetime.fromtimestamp(d["timestamp"], tz=timezone.utc).strftime("%H:%M:%S")
        d["min"]  = round(d["min"],  2)
        d["max"]  = round(d["max"],  2)
        d["mean"] = round(d["mean"], 2)
        result.append(d)
    return result


async def _latest_per_metric() -> list[dict]:
    async with aiosqlite.connect(INDUSTRIAL_DB) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT source, metric, timestamp, min, max, mean
            FROM measurements
            WHERE (source, metric, timestamp) IN (
                SELECT source, metric, MAX(timestamp)
                FROM measurements GROUP BY source, metric
            )
            ORDER BY metric
        """) as cur:
            return _fmt(await cur.fetchall())


async def _history(limit: int = 30) -> list[dict]:
    async with aiosqlite.connect(INDUSTRIAL_DB) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT source, metric, timestamp, min, max, mean
            FROM measurements
            ORDER BY timestamp DESC LIMIT ?
        """, (limit,)) as cur:
            return _fmt(await cur.fetchall())


async def _metric_count() -> int:
    try:
        async with aiosqlite.connect(INDUSTRIAL_DB) as db:
            async with db.execute(
                "SELECT COUNT(DISTINCT metric) FROM measurements"
            ) as cur:
                row = await cur.fetchone()
                return row[0] if row else 0
    except Exception:
        return 0


async def _schedule_latest() -> list[dict]:
    """Gibt alle Einträge des letzten Scrape-Batches zurück."""
    try:
        async with aiosqlite.connect(SCHEDULE_DB) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("""
                SELECT title, type, time, prof
                FROM schedule
                WHERE scraped_at = (SELECT MAX(scraped_at) FROM schedule)
                ORDER BY time
            """) as cur:
                return [dict(r) for r in await cur.fetchall()]
    except Exception:
        return []


async def _schedule_scraped_at() -> str:
    """Zeitpunkt des letzten Scrapes als lesbaren String."""
    try:
        async with aiosqlite.connect(SCHEDULE_DB) as db:
            async with db.execute(
                "SELECT MAX(scraped_at) FROM schedule"
            ) as cur:
                row = await cur.fetchone()
                if row and row[0]:
                    return datetime.fromtimestamp(row[0], tz=timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
    except Exception:
        pass
    return "–"


# ---------------------------------------------------------------------------
# Routen
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"metric_count": await _metric_count()}
    )


@app.get("/industrial", response_class=HTMLResponse)
async def industrial_view(request: Request):
    return templates.TemplateResponse(request, "industrial.html", {
        "current": await _latest_per_metric(),
        "history": await _history(30),
    })


@app.get("/api/industrial/current")
async def api_current():
    return await _latest_per_metric()


@app.get("/api/industrial/latest")
async def api_latest(limit: int = 30):
    return await _history(limit)


@app.get("/schedule", response_class=HTMLResponse)
async def schedule_view(request: Request):
    return templates.TemplateResponse(request, "schedule.html", {
        "events": await _schedule_latest(),
        "scraped_at": await _schedule_scraped_at(),
    })


@app.get("/api/schedule/latest")
@app.get("/api/schedule")
async def api_schedule_latest():
    return await _schedule_latest()


@app.get("/api/health")
async def health() -> dict:
    return {"status": 200, "message": "everything fine"}
