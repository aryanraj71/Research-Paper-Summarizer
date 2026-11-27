"""
Multi-paper comparison and semantic analysis endpoints.
"""
import uuid
import logging
from datetime import datetime
from typing import List

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.database_models import ResearchPaper, Comparison
from app.models.schemas import ComparisonRequest, ComparisonResponse, ResearchGap
from app.services.semantic_analyzer import SemanticAnalyzer
from app.services.paper_comparator import PaperComparator
from app.services.research_gap_analyzer import ResearchGapAnalyzer
from app.services.llm_service import LLMService
from app.api.dependencies import (
    get_semantic_analyzer, get_paper_comparator, 
    get_gap_analyzer, get_llm_service
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/papers/compare", response_model=ComparisonResponse)
def compare_papers(
    request: ComparisonRequest,
    db: Session = Depends(get_db),
    semantic_analyzer: SemanticAnalyzer = Depends(get_semantic_analyzer),
    comparator: PaperComparator = Depends(get_paper_comparator),
    gap_analyzer: ResearchGapAnalyzer = Depends(get_gap_analyzer),
    llm_service: LLMService = Depends(get_llm_service),
):
    """
    Compare multiple research papers across all dimensions.
    Returns:
    - Similarity matrix (cosine similarity via Sentence-BERT)
    - Structured comparison table
    - Research gaps
    - Clustering results
    """
    if len(request.paper_ids) < 2:
        raise HTTPException(status_code=400, detail="At least 2 papers required for comparison")
    
    if len(request.paper_ids) > 15:
        raise HTTPException(status_code=400, detail="Maximum 15 papers per comparison")
    
    # Fetch all papers, keeping the order they were requested in so the
    # similarity matrix rows/columns line up with the returned paper_ids.
    requested_ids = list(dict.fromkeys(request.paper_ids))
    found = {
        p.id: p
        for p in db.query(ResearchPaper).filter(ResearchPaper.id.in_(requested_ids)).all()
    }
    papers = [found[pid] for pid in requested_ids if pid in found]

    if len(papers) < 2 or len(papers) != len(requested_ids):
        raise HTTPException(status_code=404, detail="One or more papers not found")
    
    # Check all are processed
    unprocessed = [p.original_filename for p in papers if p.status != "processed"]
    if unprocessed:
        raise HTTPException(
            status_code=400,
            detail=f"Papers not yet processed: {', '.join(unprocessed)}. Wait for processing to complete."
        )
    
    # Build paper dicts for services
    paper_dicts = [
        {
            'id': p.id,
            'title': p.title or p.original_filename,
            'authors': p.authors,
            'year': p.year,
            'full_text': p.full_text or '',
            'sections': p.sections or {},
            'metadata': p.paper_metadata or {},
        }
        for p in papers
    ]
    
    # 1. Compute semantic embeddings and similarity matrix
    logger.info(f"Computing embeddings for {len(papers)} papers")
    embeddings = semantic_analyzer.compute_document_embeddings(
        [{'id': p['id'], 'text': p['full_text'][:5000]} for p in paper_dicts]
    )
    
    paper_ids_ordered = [p['id'] for p in paper_dicts]
    sim_matrix_np = semantic_analyzer.compute_similarity_matrix(paper_ids_ordered, embeddings)
    sim_matrix = sim_matrix_np.tolist()
    
    # 2. Clustering
    cluster_result = semantic_analyzer.cluster_papers(paper_ids_ordered, embeddings)
    
    # 3. Structured comparison
    logger.info("Generating structured comparison")
    comparison_data = comparator.compare_papers(paper_dicts, sim_matrix)
    
    # 4. Research gap analysis
    logger.info("Analyzing research gaps")
    gaps = gap_analyzer.analyze_gaps(paper_dicts, comparison_data)
    
    # 5. LLM enhancement (if configured)
    if llm_service.is_llm_available:
        logger.info("Enhancing gaps with LLM")
        papers_info = [{'title': p.get('title', 'Unknown'), 'research_problem': ''} for p in paper_dicts]
        gaps = llm_service.generate_research_gaps(papers_info, gaps)
    
    # Save comparison to database
    comparison_id = str(uuid.uuid4())
    comparison = Comparison(
        id=comparison_id,
        paper_ids=paper_ids_ordered,
        similarity_matrix=sim_matrix,
        comparison_data=comparison_data,
        research_gaps=gaps,
        created_at=datetime.utcnow(),
    )
    db.add(comparison)
    db.commit()
    
    return ComparisonResponse(
        comparison_id=comparison_id,
        paper_ids=paper_ids_ordered,
        paper_titles=[p['title'] for p in paper_dicts],
        similarity_matrix=sim_matrix,
        comparison_table=comparison_data.get('comparison_table', []),
        research_gaps=[
            ResearchGap(
                title=g.get('title', ''),
                description=g.get('description', ''),
                supporting_papers=g.get('supporting_papers', []),
                gap_type=g.get('gap_type', 'potential_gap'),
                frequency=g.get('frequency', 0),
            )
            for g in gaps
        ],
        clusters=cluster_result,
    )


@router.get("/comparisons/{comparison_id}", response_model=ComparisonResponse)
def get_comparison(
    comparison_id: str,
    db: Session = Depends(get_db),
):
    """Retrieve a saved comparison by ID."""
    comparison = db.query(Comparison).filter(Comparison.id == comparison_id).first()
    
    if not comparison:
        raise HTTPException(status_code=404, detail="Comparison not found")
    
    gaps = comparison.research_gaps or []
    paper_ids = comparison.paper_ids or []
    titles = {
        p.id: p.title or p.original_filename
        for p in db.query(ResearchPaper).filter(ResearchPaper.id.in_(paper_ids)).all()
    }

    return ComparisonResponse(
        comparison_id=comparison.id,
        paper_ids=paper_ids,
        paper_titles=[titles.get(pid, 'Deleted paper') for pid in paper_ids],
        similarity_matrix=comparison.similarity_matrix or [],
        comparison_table=(comparison.comparison_data or {}).get('comparison_table', []),
        research_gaps=[
            ResearchGap(
                title=g.get('title', ''),
                description=g.get('description', ''),
                supporting_papers=g.get('supporting_papers', []),
                gap_type=g.get('gap_type', 'potential_gap'),
                frequency=g.get('frequency', 0),
            )
            for g in gaps
        ],
        clusters={},
    )


@router.get("/comparisons")
def list_comparisons(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """List all saved comparisons."""
    comparisons = (
        db.query(Comparison)
        .order_by(Comparison.created_at.desc())
        .offset(skip).limit(limit)
        .all()
    )
    
    return [
        {
            "comparison_id": c.id,
            "paper_ids": c.paper_ids,
            "paper_count": len(c.paper_ids or []),
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in comparisons
    ]
