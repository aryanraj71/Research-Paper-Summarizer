"""
Main FastAPI application entry point.
Automatic Research Paper Summarization and Report Generation API.
"""
import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, SessionLocal
from app.api.routes import upload, summarize, compare, report

# Configure logging
logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize DB and directories on startup."""
    logger.info("Initializing database...")
    init_db()

    # Summaries made before the text-cleaning and scoring pipeline existed are
    # unreadable and unscored; remove them so they are regenerated on demand.
    db = SessionLocal()
    try:
        removed = summarize.purge_stale_summaries(db)
        if removed:
            logger.info(f"Removed {removed} summaries from an older summarization pipeline")
    finally:
        db.close()
    
    # Ensure directories exist
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    
    logger.info("Research Paper Summarizer API ready.")
    yield
    logger.info("Research Paper Summarizer API shutdown.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Automatic Research Paper Summarization and Report Generation API. "
        "Integrates TF-IDF, TextRank, Hugging Face BART/T5, Sentence-BERT, and LLM fallbacks."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(upload.router, prefix="/api/v1", tags=["Papers & Upload"])
app.include_router(summarize.router, prefix="/api/v1", tags=["Summarization"])
app.include_router(compare.router, prefix="/api/v1", tags=["Comparison & Semantic Analysis"])
app.include_router(report.router, prefix="/api/v1", tags=["Report Generation"])


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Automatic Research Paper Summarization & Report Generation API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "status": "healthy",
    }


@app.get("/health", tags=["Health"])
@app.get("/api/v1/health", tags=["Health"])
def health():
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "llm_provider": settings.LLM_PROVIDER,
    }
