"""Tests for multi-paper comparison service."""
import pytest
from app.services.paper_comparator import PaperComparator

@pytest.fixture
def sample_papers():
    return [
        {
            "id": "p1",
            "title": "Attention Is All You Need",
            "full_text": "We present the Transformer using self-attention on WMT14 dataset. We achieve 28.4 BLEU with Adam optimizer.",
            "sections": {
                "abstract": "We present the Transformer architecture using self-attention.",
                "methodology": "We compute scaled dot-product attention across query and key matrices.",
                "results": "Our model achieves a BLEU score of 28.4.",
                "conclusion": "A limitation of our work is quadratic memory. In the future we will test sparse models."
            },
            "metadata": {"title": "Attention Is All You Need", "year": "2021"}
        },
        {
            "id": "p2",
            "title": "TextRank: Bringing Order into Texts",
            "full_text": "We evaluate graph-based TextRank on the DUC 2002 dataset. We achieve state-of-the-art ROUGE scores using PageRank.",
            "sections": {
                "abstract": "We evaluate graph-based TextRank for extractive summarization.",
                "methodology": "We build an undirected graph of sentences connected by word overlap similarity.",
                "results": "Results show TextRank achieves an average ROUGE-1 score of 38.6.",
                "conclusion": "One limitation is the inability to paraphrase. In the future we explore neural graphs."
            },
            "metadata": {"title": "TextRank: Bringing Order into Texts", "year": "2022"}
        }
    ]

def test_compare_papers(sample_papers):
    comparator = PaperComparator()
    result = comparator.compare_papers(sample_papers)
    
    assert "comparison_table" in result
    assert "methodology_comparison" in result
    assert "dataset_comparison" in result
    assert "algorithm_comparison" in result
    
    # Check dimensions
    dims = [row["dimension"] for row in result["comparison_table"]]
    assert "Research Problem" in dims
    assert "Methodology" in dims
    assert "Main Findings" in dims
    assert "Limitations" in dims

def test_no_hallucination_on_missing_info():
    comparator = PaperComparator()
    empty_paper = [{"id": "p1", "title": "Empty Paper", "full_text": "", "sections": {}, "metadata": {}},
                   {"id": "p2", "title": "Paper 2", "full_text": "", "sections": {}, "metadata": {}}]
    result = comparator.compare_papers(empty_paper)
    
    # Values should be 'Not found in paper' instead of hallucinated text
    for row in result["comparison_table"]:
        for val in row["values"]:
            assert val["value"] == "Not found in paper" or val["value"] == []
