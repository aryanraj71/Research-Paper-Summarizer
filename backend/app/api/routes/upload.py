"""
PDF upload and text extraction endpoints.
Handles multiple PDF uploads, validation, text extraction, and metadata storage.
"""
import os
import uuid
import logging
from pathlib import Path
from datetime import datetime
from typing import List

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db, SessionLocal
from app.config import settings
from app.models.database_models import ResearchPaper, Summary, Report, Comparison
from app.models.schemas import PaperUploadResponse, PaperMetadata, DashboardStats
from app.services.pdf_extractor import PDFExtractor
from app.services.text_preprocessor import TextPreprocessor
from app.api.dependencies import get_pdf_extractor, get_text_preprocessor
from app.utils.file_validator import validate_pdf_file, check_file_size, sanitize_filename

router = APIRouter()
logger = logging.getLogger(__name__)


def process_paper_background(
    paper_id: str,
    file_path: str,
    extractor: PDFExtractor,
    preprocessor: TextPreprocessor,
):
    """Background task: extract text and preprocess paper after upload."""
    db = SessionLocal()
    try:
        paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
        if not paper:
            return
        
        paper.status = "processing"
        db.commit()
        
        # Extract text from PDF
        extraction_result = extractor.extract_from_path(file_path)
        
        if extraction_result.get('status') not in ('success',):
            paper.status = "failed"
            paper.paper_metadata = {
                "extraction_error": extraction_result.get('error', 'Extraction failed'),
                "extraction_status": extraction_result.get('status', 'failed'),
            }
            db.commit()
            return
        
        # Update paper with extracted content
        paper.full_text = extraction_result.get('full_text', '')
        paper.sections = extraction_result.get('sections', {})
        
        meta = extraction_result.get('metadata', {})
        paper.title = meta.get('title')
        paper.authors = meta.get('authors')
        paper.year = str(meta.get('year')) if meta.get('year') else None
        paper.abstract_ = meta.get('abstract')
        paper.keywords = meta.get('keywords')
        
        # Preprocess text
        prep_result = preprocessor.preprocess(paper.full_text[:50000])
        paper.preprocessed_text = prep_result.get('preprocessed_text', '')
        
        paper.paper_metadata = {
            "page_count": extraction_result.get('page_count', 0),
            "has_text": extraction_result.get('has_text', True),
            "word_count": prep_result.get('word_count', 0),
            "sections_found": list(extraction_result.get('sections', {}).keys()),
        }
        
        paper.status = "processed"
        paper.updated_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"Paper {paper_id} processed successfully")
    
    except Exception as e:
        logger.error(f"Error processing paper {paper_id}: {e}")
        try:
            paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
            if paper:
                paper.status = "failed"
                paper.paper_metadata = {"error": str(e)}
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


@router.post("/papers/upload", response_model=List[PaperUploadResponse])
async def upload_papers(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    extractor: PDFExtractor = Depends(get_pdf_extractor),
    preprocessor: TextPreprocessor = Depends(get_text_preprocessor),
):
    """
    Upload one or more research papers (PDF format).
    - Validates file type and size
    - Saves files to upload directory
    - Triggers background processing (text extraction + preprocessing)
    - Returns upload status for each file
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 files allowed per upload")
    
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    responses = []
    
    for file in files:
        paper_id = str(uuid.uuid4())
        
        # Read file content for validation
        content = await file.read()
        
        # Validate file type
        is_valid, msg = validate_pdf_file(file.filename or "unknown.pdf", content)
        if not is_valid:
            responses.append(PaperUploadResponse(
                paper_id=paper_id,
                filename=file.filename or "unknown",
                status="failed",
                message=msg,
            ))
            continue
        
        # Validate file size
        size_ok, size_msg = check_file_size(len(content), settings.MAX_FILE_SIZE_MB)
        if not size_ok:
            responses.append(PaperUploadResponse(
                paper_id=paper_id,
                filename=file.filename or "unknown",
                status="failed",
                message=size_msg,
            ))
            continue
        
        # Save file
        safe_name = sanitize_filename(file.filename or "paper.pdf")
        file_path = str(upload_dir / f"{paper_id}_{safe_name}")
        
        try:
            with open(file_path, "wb") as f:
                f.write(content)
        except Exception as e:
            responses.append(PaperUploadResponse(
                paper_id=paper_id,
                filename=file.filename or "unknown",
                status="failed",
                message=f"Failed to save file: {str(e)}",
            ))
            continue
        
        # Create database record
        paper = ResearchPaper(
            id=paper_id,
            filename=f"{paper_id}_{safe_name}",
            original_filename=file.filename or "unknown.pdf",
            file_path=file_path,
            file_size=len(content),
            full_text="",
            status="uploaded",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(paper)
        db.commit()
        
        # Queue background processing
        background_tasks.add_task(
            process_paper_background,
            paper_id, file_path, extractor, preprocessor
        )
        
        responses.append(PaperUploadResponse(
            paper_id=paper_id,
            filename=file.filename or "unknown.pdf",
            status="uploaded",
            message="File uploaded. Text extraction and NLP preprocessing started.",
        ))
    
    return responses


def _to_metadata(p: ResearchPaper) -> PaperMetadata:
    """Build the API representation of a paper, including page and word counts."""
    extra = p.paper_metadata if isinstance(p.paper_metadata, dict) else {}
    return PaperMetadata(
        id=p.id,
        filename=p.filename,
        original_filename=p.original_filename,
        title=p.title,
        authors=p.authors,
        year=p.year,
        abstract_=p.abstract_,
        keywords=p.keywords,
        sections=list((p.sections or {}).keys()) if isinstance(p.sections, dict) else [],
        status=p.status,
        file_size=p.file_size,
        page_count=extra.get("page_count") or 0,
        # Count words in the full extracted text (the stored preprocessing count
        # covers only the first 50,000 characters).
        word_count=len((p.full_text or "").split()),
        created_at=p.created_at,
    )


@router.get("/papers", response_model=List[PaperMetadata])
def list_papers(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Get list of all uploaded papers with their metadata."""
    papers = (
        db.query(ResearchPaper)
        .order_by(ResearchPaper.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    return [_to_metadata(p) for p in papers]


@router.get("/papers/{paper_id}", response_model=PaperMetadata)
def get_paper(
    paper_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific paper by ID."""
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    return _to_metadata(paper)


@router.delete("/papers/{paper_id}")
def delete_paper(
    paper_id: str,
    db: Session = Depends(get_db),
):
    """Delete a paper and its associated file."""
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    
    # Delete associated file
    if paper.file_path and os.path.exists(paper.file_path):
        try:
            os.remove(paper.file_path)
        except Exception as e:
            logger.warning(f"Could not delete file {paper.file_path}: {e}")
    
    # Delete associated summaries
    db.query(Summary).filter(Summary.paper_id == paper_id).delete()
    
    db.delete(paper)
    db.commit()
    
    return {"message": "Paper deleted successfully", "paper_id": paper_id}


@router.get("/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(
    db: Session = Depends(get_db),
):
    """Get dashboard statistics."""
    total_papers = db.query(func.count(ResearchPaper.id)).scalar() or 0
    processed_papers = db.query(func.count(ResearchPaper.id)).filter(ResearchPaper.status == "processed").scalar() or 0
    total_summaries = db.query(func.count(Summary.id)).scalar() or 0
    total_reports = db.query(func.count(Report.id)).scalar() or 0
    
    recent_papers = (
        db.query(ResearchPaper)
        .order_by(ResearchPaper.created_at.desc())
        .limit(5)
        .all()
    )
    
    return DashboardStats(
        total_papers=total_papers,
        processed_papers=processed_papers,
        total_summaries=total_summaries,
        total_comparisons=db.query(func.count(Comparison.id)).scalar() or 0,
        total_reports=total_reports,
        recent_papers=[_to_metadata(p) for p in recent_papers],
    )
