"""Application configuration using pydantic-settings."""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Research Paper Summarizer"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    DATABASE_URL: str = "sqlite:///./research_papers.db"

    UPLOAD_DIR: str = "./uploads"
    REPORTS_DIR: str = "../../generated_reports"
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: List[str] = ["pdf"]

    GEMINI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    LLM_PROVIDER: str = "local"

    BART_MODEL: str = "facebook/bart-large-cnn"
    T5_MODEL: str = "t5-base"
    SENTENCE_TRANSFORMER_MODEL: str = "all-MiniLM-L6-v2"
    # Optional GROBID server (e.g. http://localhost:8070) for section detection.
    # Empty = use the built-in PyMuPDF layout analysis. GROBID needs Docker or
    # Linux; it does not run natively on Windows.
    GROBID_URL: str = ""

    # Where Hugging Face models (BART, T5, Sentence-BERT) are downloaded to.
    MODEL_CACHE_DIR: str = "./model_cache"

    MAX_SUMMARY_LENGTH: int = 500
    MIN_SUMMARY_LENGTH: int = 100
    CHUNK_SIZE: int = 1000
    EXTRACTIVE_SENTENCES: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

# Must be set before transformers / sentence-transformers are imported.
# An HF_HOME already set in the environment takes precedence.
os.environ.setdefault("HF_HOME", os.path.abspath(settings.MODEL_CACHE_DIR))
