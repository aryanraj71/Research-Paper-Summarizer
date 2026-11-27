"""
Summarization endpoints.

Every method runs on the same input: the paper body cleaned of title block,
footnotes, equations, tables, captions and references (see utils/paper_text).
The paper's abstract is held out of that input and used as the reference the
summary is scored against with ROUGE, so the scores of different models on the
same paper are directly comparable.
"""
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_abstractive_summarizer, get_extractive_summarizer
from app.config import settings
from app.database import get_db
from app.models.database_models import ResearchPaper, Summary
from app.models.schemas import SummaryResponse
from app.services.abstractive_summarizer import AbstractiveSummarizer
from app.services.extractive_summarizer import ExtractiveSummarizer
from app.services.summary_evaluator import METRICS, rouge_scores
from app.services.summary_pdf import build_summary_pdf
from app.services.paper_structure import build_paper_document
from app.utils.paper_text import clean_abstract

router = APIRouter()
logger = logging.getLogger(__name__)

# Bump when the summarization pipeline changes so older, incompatible
# summaries are not shown or reused.
PIPELINE_VERSION = 4

DETAIL_LEVELS = ('brief', 'standard', 'detailed')

# Length of the overview: about as many words as the paper's own abstract,
# kept within a readable range. Used when no abstract is found.
OVERVIEW_MIN_WORDS = 100
OVERVIEW_MAX_WORDS = 250
OVERVIEW_DEFAULT_WORDS = 180

MODELS: Dict[str, Dict[str, str]] = {
    'tfidf': {
        'label': 'TF-IDF',
        'kind': 'extractive',
        'model_name': 'TF-IDF sentence scoring (scikit-learn)',
    },
    'textrank': {
        'label': 'TextRank',
        'kind': 'extractive',
        'model_name': 'TextRank: PageRank over sentence similarity',
    },
    'bart': {
        'label': 'BART',
        'kind': 'abstractive',
        'model_name': settings.BART_MODEL,
    },
    't5': {
        'label': 'T5',
        'kind': 'abstractive',
        'model_name': settings.T5_MODEL,
    },
}


# --------------------------------------------------------------------------- helpers

def _get_paper(paper_id: str, db: Session, require_processed: bool = True) -> ResearchPaper:
    paper = db.query(ResearchPaper).filter(ResearchPaper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail=f"Paper {paper_id} not found")
    if require_processed and paper.status != "processed":
        raise HTTPException(
            status_code=400,
            detail=f"Paper is not yet processed (status: {paper.status}). Please wait for extraction to complete.",
        )
    if require_processed and not paper.full_text:
        raise HTTPException(status_code=400, detail="Paper has no extractable text")
    return paper


def _is_current(summary: Summary) -> bool:
    meta = summary.summary_metadata if isinstance(summary.summary_metadata, dict) else {}
    return meta.get('version') == PIPELINE_VERSION


def _current_summaries(db: Session, paper_id: Optional[str] = None) -> List[Summary]:
    query = db.query(Summary)
    if paper_id:
        query = query.filter(Summary.paper_id == paper_id)
    return [s for s in query.order_by(Summary.created_at).all() if _is_current(s)]


def _word_count(sentences: List[str]) -> int:
    return sum(len(x.split()) for x in sentences)


def _to_response(summary: Summary, paper: Optional[ResearchPaper]) -> SummaryResponse:
    meta = summary.summary_metadata if isinstance(summary.summary_metadata, dict) else {}
    info = MODELS.get(summary.summary_type, {})
    overview = meta.get('overview') or [summary.content]
    sections = meta.get('sections') or []
    section_sentences = [x for sec in sections for x in sec.get('sentences', [])]
    return SummaryResponse(
        id=summary.id,
        paper_id=summary.paper_id,
        paper_title=(paper.title or paper.original_filename) if paper else None,
        summary_type=summary.summary_type,
        label=info.get('label', summary.summary_type),
        kind=info.get('kind', ''),
        model_name=meta.get('model_name') or info.get('model_name', ''),
        content=summary.content,
        sentences=overview,
        overview=overview,
        sections=sections,
        structure_source=meta.get('structure_source'),
        word_count=_word_count(overview) + _word_count(section_sentences),
        overview_word_count=_word_count(overview),
        sentence_count=len(overview) + len(section_sentences),
        source_method=meta.get('method', summary.summary_type),
        scores=meta.get('scores'),
        reference_available=bool(meta.get('reference_available')),
        params=meta.get('params', {}),
        note=meta.get('note'),
        created_at=summary.created_at,
    )


def _generate(
    paper: ResearchPaper,
    method: str,
    detail: str,
    extractive: ExtractiveSummarizer,
    abstractive: AbstractiveSummarizer,
) -> Dict[str, Any]:
    """
    Overview + section-by-section summary of a paper.

    The overview is about as long as the paper's abstract and is what gets
    scored against it. The section summaries have no fixed length: each
    section gets a share proportional to its size (set by `detail`).
    """
    doc = build_paper_document(paper.full_text, paper.abstract_, paper.file_path)
    if len(doc.all_sentences) < 3:
        raise HTTPException(
            status_code=422,
            detail="Not enough readable text was found in this paper to summarize "
                   "(it may be scanned or mostly tables and equations).",
        )

    overview_words = len(doc.abstract.split()) if doc.abstract else OVERVIEW_DEFAULT_WORDS
    overview_words = max(OVERVIEW_MIN_WORDS, min(overview_words, OVERVIEW_MAX_WORDS))

    if MODELS[method]['kind'] == 'extractive':
        overview = extractive.summarize_sentences(doc.all_sentences, method, word_budget=overview_words)['sentences']
        sections = extractive.summarize_sections(doc.sections, method, detail)
        result: Dict[str, Any] = {'overview': overview, 'sections': sections, 'method': method}
    else:
        result = abstractive.summarize_sections(doc.sections, method, detail, overview_words)

    result['sections'] = [sec for sec in result['sections'] if sec['sentences']]
    if not result['overview'] and not result['sections']:
        raise HTTPException(status_code=500, detail=f"Failed to generate {MODELS[method]['label']} summary")

    result['scores'] = rouge_scores(' '.join(result['overview']), doc.abstract)
    result['reference_available'] = doc.abstract is not None
    result['input_sentences'] = len(doc.all_sentences)
    result['structure_source'] = doc.source
    return result


def _plain_text(overview: List[str], sections: List[Dict[str, Any]]) -> str:
    parts = ['Overview: ' + ' '.join(overview)] if overview else []
    parts += [f"{sec['title']}: " + ' '.join(sec['sentences']) for sec in sections]
    return '\n\n'.join(parts)


# ------------------------------------------------------------------------- endpoints

@router.post("/papers/{paper_id}/summarize/{method}", response_model=SummaryResponse)
def summarize(
    paper_id: str,
    method: str,
    detail: str = 'standard',
    force: bool = False,
    db: Session = Depends(get_db),
    extractive: ExtractiveSummarizer = Depends(get_extractive_summarizer),
    abstractive: AbstractiveSummarizer = Depends(get_abstractive_summarizer),
):
    """
    Summarize a paper with one method: tfidf, textrank, bart or t5.

    Returns a short overview (about the length of the paper's abstract, and
    scored against it) plus a summary of every section of the paper.
    `detail` (brief | standard | detailed) sets how much of each section is
    kept. A BART or T5 summary at the same detail level is reused unless
    `force` is true, because those models take minutes to run on a CPU.
    """
    if method not in MODELS:
        raise HTTPException(status_code=404, detail=f"Unknown summarization method '{method}'")
    if detail not in DETAIL_LEVELS:
        raise HTTPException(status_code=400, detail=f"detail must be one of: {', '.join(DETAIL_LEVELS)}")
    paper = _get_paper(paper_id, db)
    params = {'detail': detail}

    existing = [s for s in _current_summaries(db, paper_id) if s.summary_type == method]
    reusable = MODELS[method]['kind'] == 'abstractive' and not force
    if reusable and existing and existing[-1].summary_metadata.get('params') == params:
        return _to_response(existing[-1], paper)

    result = _generate(paper, method, detail, extractive, abstractive)

    db.query(Summary).filter(Summary.paper_id == paper_id, Summary.summary_type == method).delete()
    summary = Summary(
        id=str(uuid.uuid4()),
        paper_id=paper_id,
        summary_type=method,
        content=_plain_text(result['overview'], result['sections']),
        summary_metadata={
            'version': PIPELINE_VERSION,
            'params': params,
            'method': result.get('method', method),
            'model_name': MODELS[method]['model_name'] if result.get('model') != 'none' else 'Fallback (model unavailable)',
            'overview': result['overview'],
            'sections': result['sections'],
            'structure_source': result['structure_source'],
            'scores': result['scores'],
            'reference_available': result['reference_available'],
            'input_sentences': result['input_sentences'],
            'chunks_processed': result.get('chunks_processed'),
            'note': result.get('note'),
        },
        created_at=datetime.utcnow(),
    )
    db.add(summary)
    db.commit()
    return _to_response(summary, paper)


@router.get("/papers/{paper_id}/summaries", response_model=List[SummaryResponse])
def get_all_summaries(paper_id: str, db: Session = Depends(get_db)):
    """All current summaries of a paper, one per method."""
    paper = _get_paper(paper_id, db, require_processed=False)
    return [_to_response(s, paper) for s in _current_summaries(db, paper_id)]


@router.get("/summaries/overview")
def summaries_overview(db: Session = Depends(get_db)):
    """Papers that have at least one summary, with the methods already run on each."""
    by_paper: Dict[str, Dict[str, Any]] = {}
    for s in _current_summaries(db):
        meta = s.summary_metadata or {}
        entry = by_paper.setdefault(s.paper_id, {'paper_id': s.paper_id, 'methods': {}, 'last_summarized': None})
        stamp = s.created_at.isoformat() if s.created_at else None
        entry['methods'][s.summary_type] = {
            'scores': meta.get('scores'),
            'word_count': _to_response(s, None).word_count,
            'created_at': stamp,
        }
        if stamp and (entry['last_summarized'] is None or stamp > entry['last_summarized']):
            entry['last_summarized'] = stamp

    papers = {
        p.id: p for p in db.query(ResearchPaper).filter(ResearchPaper.id.in_(list(by_paper))).all()
    }
    overview = []
    for paper_id, entry in by_paper.items():
        paper = papers.get(paper_id)
        if not paper:
            continue
        entry['title'] = paper.title or paper.original_filename
        entry['has_abstract'] = clean_abstract(paper.full_text or '', paper.abstract_) is not None
        overview.append(entry)
    overview.sort(key=lambda e: e['last_summarized'] or '', reverse=True)
    return overview


@router.get("/summaries/model-scores")
def model_scores(paper_id: Optional[str] = None, db: Session = Depends(get_db)):
    """
    ROUGE scores per method: for one paper (if given) and averaged over every
    paper the method has been run on, so methods can be compared before running.
    """
    collected: Dict[str, List[Dict[str, float]]] = {m: [] for m in MODELS}
    for_paper: Dict[str, Optional[Dict[str, float]]] = {m: None for m in MODELS}
    for s in _current_summaries(db):
        scores = (s.summary_metadata or {}).get('scores')
        if s.summary_type not in MODELS or not scores:
            continue
        collected[s.summary_type].append(scores)
        if s.paper_id == paper_id:
            for_paper[s.summary_type] = scores

    result = {}
    for method, info in MODELS.items():
        runs = collected[method]
        average = None
        if runs:
            average = {k: round(sum(r[k] for r in runs) / len(runs), 4) for k in METRICS}
        result[method] = {
            **info,
            'paper': for_paper[method],
            'average': average,
            'papers_scored': len(runs),
        }
    return result


@router.get("/papers/{paper_id}/summaries/pdf")
def download_summaries_pdf(
    paper_id: str,
    methods: str = Query(..., description="Comma-separated methods, e.g. tfidf,bart"),
    db: Session = Depends(get_db),
):
    """
    PDF of one summary, or of several side by side with a score table.
    Only methods that have already been run on the paper can be included.
    """
    paper = _get_paper(paper_id, db, require_processed=False)
    wanted = list(dict.fromkeys(m.strip() for m in methods.split(',') if m.strip()))
    unknown = [m for m in wanted if m not in MODELS]
    if not wanted or unknown:
        raise HTTPException(status_code=400, detail=f"Unknown or missing methods: {', '.join(unknown) or 'none given'}")

    available = {s.summary_type: _to_response(s, paper) for s in _current_summaries(db, paper_id)}
    missing = [MODELS[m]['label'] for m in wanted if m not in available]
    if missing:
        raise HTTPException(status_code=404, detail=f"Generate these summaries first: {', '.join(missing)}")

    title = paper.title or paper.original_filename
    pdf_bytes = build_summary_pdf(title, [available[m] for m in wanted])
    safe_title = ''.join(c if c.isalnum() else '_' for c in title)[:60].strip('_') or 'paper'
    return Response(
        content=pdf_bytes,
        media_type='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{safe_title}_{"_".join(wanted)}_summary.pdf"'},
    )


def purge_stale_summaries(db: Session) -> int:
    """Delete summaries made by an older, incompatible pipeline version."""
    stale = [s for s in db.query(Summary).all() if not _is_current(s)]
    for s in stale:
        db.delete(s)
    db.commit()
    return len(stale)
