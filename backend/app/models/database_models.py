"""SQLAlchemy ORM database models."""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, DateTime, JSON, ForeignKey
)
from app.database import Base


def _new_uuid() -> str:
    return str(uuid.uuid4())


class ResearchPaper(Base):
    """Model representing an uploaded research paper."""
    __tablename__ = "research_papers"

    id = Column(String, primary_key=True, default=_new_uuid)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    title = Column(String, nullable=True)
    authors = Column(String, nullable=True)
    year = Column(String, nullable=True)
    abstract_ = Column(String, nullable=True)
    keywords = Column(String, nullable=True)
    full_text = Column(Text, nullable=False)
    preprocessed_text = Column(Text, nullable=True)
    sections = Column(JSON, nullable=True)
    paper_metadata = Column(JSON, nullable=True)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="uploaded")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class Summary(Base):
    """Model representing a generated summary for a paper."""
    __tablename__ = "summaries"

    id = Column(String, primary_key=True, default=_new_uuid)
    paper_id = Column(String, ForeignKey("research_papers.id"), nullable=False)
    summary_type = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    summary_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Comparison(Base):
    """Model representing a multi-paper comparison."""
    __tablename__ = "comparisons"

    id = Column(String, primary_key=True, default=_new_uuid)
    paper_ids = Column(JSON, nullable=False)
    similarity_matrix = Column(JSON, nullable=True)
    comparison_data = Column(JSON, nullable=True)
    research_gaps = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Report(Base):
    """Model representing a generated report."""
    __tablename__ = "reports"

    id = Column(String, primary_key=True, default=_new_uuid)
    comparison_id = Column(String, nullable=True)
    title = Column(String, nullable=False)
    file_path_pdf = Column(String, nullable=True)
    file_path_docx = Column(String, nullable=True)
    status = Column(String, nullable=False, default="pending")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
