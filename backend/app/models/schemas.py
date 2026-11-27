"""Pydantic v2 schemas for request/response validation."""
from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, field_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class PaperStatus(str, enum.Enum):
    uploaded = "uploaded"
    processing = "processing"
    processed = "processed"
    failed = "failed"


class SummaryType(str, enum.Enum):
    tfidf = "tfidf"
    textrank = "textrank"
    bart = "bart"
    t5 = "t5"
    llm = "llm"


# ---------------------------------------------------------------------------
# Paper models
# ---------------------------------------------------------------------------

class PaperSection(BaseModel):
    name: str
    content: str
    word_count: Optional[int] = 0


class PaperMetadata(BaseModel):
    id: str
    filename: str
    original_filename: str
    title: Optional[str] = None
    authors: Optional[str] = None
    year: Optional[str] = None
    abstract_: Optional[str] = None
    keywords: Optional[str] = None
    sections: Optional[Union[List[str], List[PaperSection], Dict[str, Any]]] = None
    status: Union[PaperStatus, str]
    file_size: int
    page_count: int = 0
    word_count: int = 0
    created_at: datetime


class PaperUploadResponse(BaseModel):
    paper_id: str
    filename: str
    status: Union[PaperStatus, str]
    message: str


# ---------------------------------------------------------------------------
# Summary models
# ---------------------------------------------------------------------------

class SummaryRequest(BaseModel):
    paper_id: str
    summary_types: List[SummaryType]


class SummaryResponse(BaseModel):
    id: Optional[str] = None
    paper_id: str
    paper_title: Optional[str] = None
    summary_type: Union[SummaryType, str]
    label: str = ''
    kind: str = ''
    model_name: str = ''
    content: str
    # The overview: about as long as the paper's abstract, and the part scored.
    sentences: List[str] = []
    overview: List[str] = []
    # Section-by-section summary: [{"title": str, "sentences": [str, ...]}]
    sections: List[Dict[str, Any]] = []
    structure_source: Optional[str] = None  # grobid | layout | fallback
    word_count: int
    overview_word_count: int = 0
    sentence_count: int = 0
    source_method: str
    # ROUGE F1 (rouge1, rouge2, rougeL) against the paper's own abstract;
    # None when no abstract could be found to compare with.
    scores: Optional[Dict[str, float]] = None
    reference_available: bool = False
    params: Dict[str, Any] = {}
    note: Optional[str] = None
    created_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Comparison models
# ---------------------------------------------------------------------------

class ComparisonRequest(BaseModel):
    paper_ids: List[str]

    @field_validator("paper_ids")
    @classmethod
    def at_least_two(cls, v: List[str]) -> List[str]:
        if len(v) < 2:
            raise ValueError("At least 2 paper IDs are required for comparison")
        return v


class ResearchGap(BaseModel):
    title: str
    description: str
    supporting_papers: Optional[List[str]] = []
    gap_type: Optional[str] = "potential_gap"
    frequency: Optional[int] = 0


class ComparisonResponse(BaseModel):
    comparison_id: str
    paper_ids: List[str]
    paper_titles: List[str] = []
    similarity_matrix: List[List[float]]
    comparison_table: Any
    research_gaps: List[ResearchGap]
    clusters: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Report models
# ---------------------------------------------------------------------------

class ReportRequest(BaseModel):
    comparison_id: str
    title: Optional[str] = None
    author: Optional[str] = None
    executive_summary: Optional[str] = None
    include_comparison: bool = True
    include_gaps: bool = True
    include_sections: Optional[List[str]] = [
        "executive_summary", "papers_overview", "methodology_comparison",
        "findings", "research_gaps", "conclusion", "references"
    ]


class ReportResponse(BaseModel):
    report_id: str
    title: str
    status: str
    download_url_pdf: Optional[str] = None
    download_url_docx: Optional[str] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardStats(BaseModel):
    total_papers: int
    processed_papers: int
    total_summaries: int
    total_comparisons: int = 0
    total_reports: int
    recent_papers: List[PaperMetadata]
