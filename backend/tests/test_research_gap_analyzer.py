"""Tests for research gap identification module."""
import pytest
from app.services.research_gap_analyzer import ResearchGapAnalyzer

@pytest.fixture
def sample_papers_with_limitations():
    return [
        {
            "id": "p1",
            "title": "Deep Transformers for Clinical Summarization",
            "full_text": "Our model achieves high performance but computational cost and training time are high limitations.",
            "sections": {
                "conclusion": "A major limitation of our method is the computational cost and training time required for fine-tuning. In the future, sparse attention should be explored."
            },
            "metadata": {"title": "Paper 1"}
        },
        {
            "id": "p2",
            "title": "Cross-Domain Biomedical Summarization",
            "full_text": "We evaluate biomedical summaries. Computational cost and memory limitations prevent deployment on mobile devices.",
            "sections": {
                "conclusion": "High computational cost is a primary limitation of deep transformers. In the future, lightweight models will be investigated."
            },
            "metadata": {"title": "Paper 2"}
        }
    ]

def test_analyze_gaps_finds_common_limitations(sample_papers_with_limitations):
    analyzer = ResearchGapAnalyzer()
    gaps = analyzer.analyze_gaps(sample_papers_with_limitations)
    
    assert len(gaps) > 0
    # Every gap description must state relative nature to uploaded papers
    for gap in gaps:
        assert "Potential research gap within the uploaded papers" in gap["description"] or "insufficient" in gap["title"].lower()

def test_insufficient_papers_handling():
    analyzer = ResearchGapAnalyzer()
    gaps = analyzer.analyze_gaps([{"id": "p1", "full_text": "Single paper"}])
    assert len(gaps) == 1
    assert "Insufficient" in gaps[0]["title"]
