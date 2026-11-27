"""
Report generation endpoints.
Generates downloadable PDF and DOCX research reports.
"""
import os
import uuid
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models.database_models import ResearchPaper, Comparison, Report, Summary
from app.models.schemas import ReportRequest, ReportResponse
from app.services.report_generator import ReportGenerator
from app.api.dependencies import get_report_generator
from app.api.routes.summarize import PIPELINE_VERSION

router = APIRouter()
logger = logging.getLogger(__name__)


def _generate_report_background(
    report_id: str,
    report_data: dict,
    generator: ReportGenerator,
):
    """Background task for report generation."""
    db = SessionLocal()
    try:
        report = db.query(Report).filter(Report.id == report_id).first()
        if not report:
            return
        
        report.status = "generating"
        db.commit()
        
        paths = generator.generate_report(report_data, report_id=report_id)
        
        report.file_path_pdf = paths.get('pdf_path')
        report.file_path_docx = paths.get('docx_path')
        report.status = "completed"
        db.commit()
        
        logger.info(f"Report {report_id} generated successfully")
    
    except Exception as e:
        logger.error(f"Report generation failed for {report_id}: {e}")
        try:
            report = db.query(Report).filter(Report.id == report_id).first()
            if report:
                report.status = "failed"
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


@router.post("/reports/generate", response_model=ReportResponse)
def generate_report(
    request: ReportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    generator: ReportGenerator = Depends(get_report_generator),
):
    """
    Generate a research report from a comparison.
    Returns immediately with report ID; generation happens in background.
    """
    comparison = db.query(Comparison).filter(Comparison.id == request.comparison_id).first()
    if not comparison:
        raise HTTPException(status_code=404, detail="Comparison not found")
    
    paper_ids = comparison.paper_ids or []
    papers = db.query(ResearchPaper).filter(ResearchPaper.id.in_(paper_ids)).all()
    
    # Fetch summaries for each paper
    summaries_dict = {}
    for paper in papers:
        sums = [
            s for s in db.query(Summary).filter(Summary.paper_id == paper.id).all()
            if (s.summary_metadata or {}).get('version') == PIPELINE_VERSION
        ]
        if sums:
            summaries_dict[paper.id] = {
                s.summary_type: {'summary': s.content}
                for s in sums
            }
    
    report_title = request.title or f"Research Analysis Report — {len(papers)} Papers"
    
    papers_data = [
        {
            'id': p.id,
            'title': p.title or p.original_filename,
            'authors': p.authors or 'Not found in paper',
            'year': p.year or 'Not found in paper',
            'abstract': p.abstract_ or '',
            'metadata': p.paper_metadata or {},
        }
        for p in papers
    ]
    
    report_data = {
        'title': report_title,
        'author': (request.author or '').strip(),
        'papers': papers_data,
        'summaries': summaries_dict,
        'comparison': (comparison.comparison_data or {}) if request.include_comparison else {},
        'research_gaps': (comparison.research_gaps or []) if request.include_gaps else [],
        'executive_summary': (request.executive_summary or '').strip() or (
            f"This academic report presents an automated comparative analysis of {len(papers)} research papers. "
            f"Content was extracted and processed using traditional NLP (TF-IDF, TextRank), "
            f"deep learning abstractive models (BART, T5), and semantic similarity with Sentence-BERT embeddings. "
            f"Common findings, comparative matrices, and identified research gaps are summarized below."
        ),
    }
    
    report_id = str(uuid.uuid4())
    report = Report(
        id=report_id,
        comparison_id=request.comparison_id,
        title=report_title,
        status="pending",
        created_at=datetime.utcnow(),
    )
    db.add(report)
    db.commit()
    
    # Queue background generation
    background_tasks.add_task(
        _generate_report_background,
        report_id, report_data, generator
    )
    
    return ReportResponse(
        report_id=report_id,
        title=report_title,
        status="pending",
        download_url_pdf=None,
        download_url_docx=None,
        created_at=datetime.utcnow(),
    )


@router.get("/reports/{report_id}", response_model=ReportResponse)
def get_report_status(
    report_id: str,
    db: Session = Depends(get_db),
):
    """Get report status and download URLs."""
    report = db.query(Report).filter(Report.id == report_id).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return ReportResponse(
        report_id=report.id,
        title=report.title,
        status=report.status,
        download_url_pdf=f"/api/v1/reports/{report_id}/download/pdf" if report.file_path_pdf else None,
        download_url_docx=f"/api/v1/reports/{report_id}/download/docx" if report.file_path_docx else None,
        created_at=report.created_at,
    )


@router.get("/reports/{report_id}/download/pdf")
def download_pdf(
    report_id: str,
    db: Session = Depends(get_db),
):
    """Download the PDF version of a report."""
    report = db.query(Report).filter(Report.id == report_id).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != "completed" or not report.file_path_pdf:
        raise HTTPException(status_code=400, detail="PDF report not yet available")
    if not os.path.exists(report.file_path_pdf):
        raise HTTPException(status_code=404, detail="PDF file not found on disk")
    
    return FileResponse(
        path=report.file_path_pdf,
        media_type="application/pdf",
        filename=os.path.basename(report.file_path_pdf),
    )


@router.get("/reports/{report_id}/download/docx")
def download_docx(
    report_id: str,
    db: Session = Depends(get_db),
):
    """Download the DOCX version of a report."""
    report = db.query(Report).filter(Report.id == report_id).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != "completed" or not report.file_path_docx:
        raise HTTPException(status_code=400, detail="DOCX report not yet available")
    if not os.path.exists(report.file_path_docx):
        raise HTTPException(status_code=404, detail="DOCX file not found on disk")
    
    return FileResponse(
        path=report.file_path_docx,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=os.path.basename(report.file_path_docx),
    )


@router.get("/reports")
def list_reports(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """List all generated reports."""
    reports = (
        db.query(Report)
        .order_by(Report.created_at.desc())
        .offset(skip).limit(limit)
        .all()
    )
    
    paper_counts = {
        c.id: len(c.paper_ids or [])
        for c in db.query(Comparison).filter(
            Comparison.id.in_([r.comparison_id for r in reports if r.comparison_id])
        ).all()
    }

    return [
        {
            "report_id": r.id,
            "title": r.title,
            "status": r.status,
            "paper_count": paper_counts.get(r.comparison_id, 0),
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "has_pdf": bool(r.file_path_pdf),
            "has_docx": bool(r.file_path_docx),
        }
        for r in reports
    ]
