from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import Optional
from pathlib import Path
from db import DB

BASE_DIR = Path(__file__).parent.parent

app: FastAPI = FastAPI(
        title="Anzeigeknecht",
        description="Die API für den Prozessmonitor",
        version="0.1.0"
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

templates = Jinja2Templates(directory=BASE_DIR / "templates")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    db: DB = DB(f"{str(BASE_DIR)}/dumm.db")
    data = db.read("data")
    title: str = "Anzeigeknecht"
    count: int = 42
    is_active: bool = True

    return templates.TemplateResponse(request, "index.html", {
        "title": title,
        "count": count,
        "is_active": is_active,
        "data": data
        })

@app.get("/api/health")
async def health() -> dict:
    return {"status": 200, "message": "everything fine"}
