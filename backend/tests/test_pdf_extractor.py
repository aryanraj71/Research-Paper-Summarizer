"""Tests for PDF text extraction service."""
import os
import pytest
from app.services.pdf_extractor import PDFExtractor

@pytest.fixture
def sample_pdf_path():
    path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../sample_papers/paper1_transformers_nmt.pdf"))
    if not os.path.exists(path):
        pytest.skip(f"Sample PDF not found at {path}")
    return path

def test_extract_valid_pdf(sample_pdf_path):
    extractor = PDFExtractor()
    result = extractor.extract_from_path(sample_pdf_path)
    
    assert result["status"] == "success"
    assert result["has_text"] is True
    assert len(result["full_text"]) > 100
    assert result["page_count"] >= 1
    assert "metadata" in result
    assert "sections" in result

def test_extract_sections(sample_pdf_path):
    extractor = PDFExtractor()
    result = extractor.extract_from_path(sample_pdf_path)
    sections = result["sections"]
    
    # Standard sections should be detected
    assert len(sections) > 0
    assert any(sec in sections for sec in ["abstract", "introduction", "methodology", "conclusion"])

def test_extract_corrupted_file(tmp_path):
    corrupt_pdf = tmp_path / "corrupt.pdf"
    corrupt_pdf.write_bytes(b"not a valid pdf format header")
    
    extractor = PDFExtractor()
    result = extractor.extract_from_path(str(corrupt_pdf))
    assert result["status"] in ("corrupted", "error", "no_text")
