"""Tests for PDF and DOCX report generation."""
import os
import pytest
from app.services.report_generator import ReportGenerator

def test_generate_pdf_and_docx(tmp_path):
    generator = ReportGenerator(output_dir=str(tmp_path))
    
    report_data = {
        "title": "Academic Research Evaluation Report",
        "papers": [
            {"id": "p1", "title": "Paper One", "authors": "Author A", "year": "2023"},
            {"id": "p2", "title": "Paper Two", "authors": "Author B", "year": "2022"}
        ],
        "summaries": {
            "p1": {"tfidf": {"summary": "TF-IDF summary of paper 1."}, "textrank": {"summary": "TextRank summary of paper 1."}},
            "p2": {"tfidf": {"summary": "TF-IDF summary of paper 2."}}
        },
        "comparison": {
            "comparison_table": [
                {"dimension": "Research Problem", "values": [{"value": "Machine translation"}, {"value": "Summarization"}]},
                {"dimension": "Methodology", "values": [{"value": "Transformer"}, {"value": "TextRank"}]}
            ]
        },
        "research_gaps": [
            {
                "title": "Computational Complexity",
                "description": "Potential research gap within the uploaded papers: quadratic memory scaling.",
                "supporting_papers": ["Paper One", "Paper Two"]
            }
        ],
        "executive_summary": "Executive summary of automated comparative analysis."
    }
    
    paths = generator.generate_report(report_data, report_id="unit_test")
    
    assert "pdf_path" in paths
    assert "docx_path" in paths
    assert os.path.exists(paths["pdf_path"])
    assert os.path.exists(paths["docx_path"])
    assert os.path.getsize(paths["pdf_path"]) > 1000
    assert os.path.getsize(paths["docx_path"]) > 1000
