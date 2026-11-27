"""FastAPI dependency injection functions."""
from fastapi import Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.pdf_extractor import PDFExtractor
from app.services.text_preprocessor import TextPreprocessor
from app.services.extractive_summarizer import ExtractiveSummarizer
from app.services.abstractive_summarizer import AbstractiveSummarizer
from app.services.semantic_analyzer import SemanticAnalyzer
from app.services.paper_comparator import PaperComparator
from app.services.research_gap_analyzer import ResearchGapAnalyzer
from app.services.llm_service import LLMService
from app.services.report_generator import ReportGenerator
from app.config import settings

# Singleton service instances (lazy-loaded)
_pdf_extractor = None
_text_preprocessor = None
_extractive_summarizer = None
_abstractive_summarizer = None
_semantic_analyzer = None
_paper_comparator = None
_gap_analyzer = None
_llm_service = None
_report_generator = None

def get_pdf_extractor() -> PDFExtractor:
    global _pdf_extractor
    if _pdf_extractor is None:
        _pdf_extractor = PDFExtractor()
    return _pdf_extractor

def get_text_preprocessor() -> TextPreprocessor:
    global _text_preprocessor
    if _text_preprocessor is None:
        _text_preprocessor = TextPreprocessor()
    return _text_preprocessor

def get_extractive_summarizer() -> ExtractiveSummarizer:
    global _extractive_summarizer
    if _extractive_summarizer is None:
        _extractive_summarizer = ExtractiveSummarizer()
    return _extractive_summarizer

def get_abstractive_summarizer() -> AbstractiveSummarizer:
    global _abstractive_summarizer
    if _abstractive_summarizer is None:
        _abstractive_summarizer = AbstractiveSummarizer(settings.BART_MODEL, settings.T5_MODEL)
    return _abstractive_summarizer

def get_semantic_analyzer() -> SemanticAnalyzer:
    global _semantic_analyzer
    if _semantic_analyzer is None:
        _semantic_analyzer = SemanticAnalyzer(settings.SENTENCE_TRANSFORMER_MODEL)
    return _semantic_analyzer

def get_paper_comparator() -> PaperComparator:
    global _paper_comparator
    if _paper_comparator is None:
        _paper_comparator = PaperComparator()
    return _paper_comparator

def get_gap_analyzer() -> ResearchGapAnalyzer:
    global _gap_analyzer
    if _gap_analyzer is None:
        _gap_analyzer = ResearchGapAnalyzer()
    return _gap_analyzer

def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service

def get_report_generator() -> ReportGenerator:
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator(settings.REPORTS_DIR)
    return _report_generator
