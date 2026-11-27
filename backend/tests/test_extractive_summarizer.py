"""Tests for TF-IDF and TextRank extractive summarization algorithms."""
import pytest
from app.services.extractive_summarizer import ExtractiveSummarizer

SAMPLE_TEXT = (
    "Neural machine translation has made rapid progress in recent years. "
    "Our goal is to replace recurrence with multi-head self-attention mechanisms. "
    "The problem of sequential computation constraints in recurrent networks hinders parallelization during training. "
    "In this work, we present an end-to-end self-attention network that allows significantly faster convergence. "
    "Previous approaches relied on recurrent architectures such as LSTM and GRU. "
    "Our proposed architecture relies entirely on multi-head attention. "
    "We compute scaled dot-product attention across query, key, and value matrices. "
    "Our model achieves a BLEU score of 28.4 on WMT14, establishing state-of-the-art performance. "
    "One limitation of our approach is the quadratic memory requirement for long context windows. "
    "In the future, we plan to investigate sparse attention patterns and cross-lingual pre-training."
)

@pytest.fixture
def summarizer():
    return ExtractiveSummarizer()

def test_tfidf_summarization(summarizer):
    result = summarizer.tfidf_summarize(SAMPLE_TEXT, num_sentences=3, return_scores=True)
    
    assert "summary" in result
    assert result["method"] == "tfidf"
    assert result["num_sentences"] == 3
    assert len(result["summary"]) > 50
    # Selected sentences should come from original text
    assert any(sentence in SAMPLE_TEXT for sentence in result["summary"].split(". "))

def test_textrank_summarization(summarizer):
    result = summarizer.textrank_summarize(SAMPLE_TEXT, num_sentences=3, return_scores=True)
    
    assert "summary" in result
    assert result["method"] == "textrank"
    assert result["num_sentences"] == 3
    assert len(result["summary"]) > 50

def test_summarize_short_text(summarizer):
    short_text = "This is a single short sentence."
    res = summarizer.tfidf_summarize(short_text, num_sentences=3)
    assert res["summary"] == short_text

def test_hierarchical_long_document(summarizer):
    long_text = SAMPLE_TEXT * 10
    res = summarizer.summarize_long_document(long_text, method="textrank", num_sentences=4)
    assert "summary" in res
    assert len(res["summary"]) > 50
