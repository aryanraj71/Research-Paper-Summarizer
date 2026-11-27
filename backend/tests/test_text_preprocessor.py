"""Tests for NLP text preprocessing pipeline."""
import pytest
from app.services.text_preprocessor import TextPreprocessor

@pytest.fixture
def preprocessor():
    return TextPreprocessor()

def test_preprocess_cleaning(preprocessor):
    raw_text = "This is a test paper with   extra   spaces\n\n\nand http://arxiv.org/abs/1234.5678 URL."
    cleaned = preprocessor.clean_text(raw_text)
    assert "http://" not in cleaned
    assert "   " not in cleaned
    assert "test paper" in cleaned

def test_preprocess_sentence_segmentation(preprocessor):
    text = "Machine learning models have achieved impressive results. However, domain adaptation remains challenging. We propose a new method."
    sentences = preprocessor.segment_sentences(text)
    assert len(sentences) >= 2
    assert "Machine learning models" in sentences[0]

def test_preprocess_pipeline(preprocessor):
    text = "Transformers utilize self-attention mechanisms to learn contextual representations. These models significantly outperform recurrent neural networks."
    result = preprocessor.preprocess(text)
    
    assert "cleaned_text" in result
    assert "tokens" in result
    assert "sentences" in result
    assert "preprocessed_text" in result
    assert result["word_count"] > 0
    assert len(result["tokens"]) > 0

def test_preprocess_preserves_technical_negations(preprocessor):
    # 'not' should not be stripped as stopword because negations alter meaning
    tokens = preprocessor.tokenize("This method is not effective")
    filtered = preprocessor.remove_stopwords(tokens)
    assert "not" in filtered
