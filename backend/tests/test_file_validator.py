"""Tests for file validation utilities."""
import pytest
from app.utils.file_validator import (
    validate_pdf_file,
    check_file_size,
    sanitize_filename,
    is_valid_extension,
)

def test_validate_pdf_file_valid():
    content = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
    is_valid, msg = validate_pdf_file("paper.pdf", content)
    assert is_valid is True
    assert "Valid" in msg

def test_validate_pdf_file_invalid_extension():
    content = b"%PDF-1.4 test"
    is_valid, msg = validate_pdf_file("paper.docx", content)
    assert is_valid is False
    assert "PDF files are accepted" in msg

def test_validate_pdf_file_invalid_content():
    content = b"Not a PDF file content"
    is_valid, msg = validate_pdf_file("fake.pdf", content)
    assert is_valid is False
    assert "not appear to be a valid PDF" in msg

def test_check_file_size():
    # 5MB in bytes
    size_5mb = 5 * 1024 * 1024
    ok, _ = check_file_size(size_5mb, max_mb=50)
    assert ok is True

    # 55MB in bytes
    size_55mb = 55 * 1024 * 1024
    ok, msg = check_file_size(size_55mb, max_mb=50)
    assert ok is False
    assert "exceeds limit" in msg

def test_sanitize_filename():
    assert sanitize_filename("my cool paper!.pdf") == "my_cool_paper_.pdf"
    assert sanitize_filename("paper#123 (revised).pdf") == "paper_123__revised_.pdf"
    assert sanitize_filename("clean_name.pdf") == "clean_name.pdf"

def test_is_valid_extension():
    assert is_valid_extension("paper.pdf") is True
    assert is_valid_extension("PAPER.PDF") is True
    assert is_valid_extension("paper.txt") is False
    assert is_valid_extension("paper.doc") is False
