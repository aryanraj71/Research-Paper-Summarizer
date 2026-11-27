"""
Tests for API route endpoints.
Tests route handlers synchronously using standard fixtures.
"""
import pytest
from app.database import init_db, SessionLocal
from app.main import root, health
from app.api.routes.upload import list_papers, get_dashboard_stats, get_paper
from fastapi import HTTPException

@pytest.fixture(scope="module", autouse=True)
def setup_database():
    init_db()

@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def test_root_endpoint():
    res = root()
    assert "status" in res or "message" in res
    assert res.get("status") == "healthy"

def test_health_endpoint():
    res = health()
    assert res["status"] == "healthy"
    assert "llm_provider" in res

def test_list_papers_endpoint(db):
    papers = list_papers(skip=0, limit=10, db=db)
    assert isinstance(papers, list)

def test_dashboard_stats_endpoint(db):
    stats = get_dashboard_stats(db=db)
    assert hasattr(stats, "total_papers")
    assert hasattr(stats, "processed_papers")
    assert stats.total_papers >= 0

def test_get_nonexistent_paper_404(db):
    with pytest.raises(HTTPException) as exc_info:
        get_paper(paper_id="non-existent-uuid-12345", db=db)
    assert exc_info.value.status_code == 404
