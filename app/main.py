from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pathlib import Path
import logging

from app.api.routes import router as api_router
from app.db.session import init_db

app = FastAPI(
    title="Doc Service (OpenAI + SQLite)",
    version="1.0.0",
    description="Upload documents, classify them, and extract structured data using OpenAI + FastAPI",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS (leave permissive for local dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- Serve Frontend ----
frontend_dir = Path(__file__).parent / "frontend"
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.get("/", response_class=HTMLResponse)
def index():
    # Serve the minimal UI
    return (frontend_dir / "index.html").read_text(encoding="utf-8")

# ---- Startup ----
@app.on_event("startup")
def on_startup():
    logging.info("Initializing database…")
    init_db()
    logging.info("Database ready ✅")

# ---- API ----
app.include_router(api_router, prefix="/v1")
