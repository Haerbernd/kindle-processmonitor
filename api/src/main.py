from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import Optional
from pathlib import Path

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
    return templates.TemplateResponse(request, "index.html")

@app.get("/api/health")
async def health() -> dict:
    return {"status": 200, "message": "everything fine"}
