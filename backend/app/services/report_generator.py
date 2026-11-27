"""
Report generation service.
Generates professional academic reports in PDF (ReportLab) and DOCX (python-docx) formats.
"""
import os
import uuid
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch, cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, HRFlowable
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    logger.warning("ReportLab not available.")

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx not available.")


class ReportGenerator:
    """
    Generates comprehensive research reports in PDF and DOCX formats.
    
    Reports include:
    - Executive summary
    - Paper summaries
    - Comparative analysis tables
    - Research gaps
    - Future directions
    - References
    """
    
    def __init__(self, output_dir: str = "../../generated_reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.generation_date = datetime.now().strftime("%B %d, %Y")
    
    def generate_report(
        self,
        report_data: Dict[str, Any],
        report_id: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Generate both PDF and DOCX versions of the report.
        
        Args:
            report_data: Complete report data including papers, summaries, comparison
            report_id: Optional ID for file naming
            
        Returns:
            Dict with 'pdf_path' and 'docx_path' keys
        """
        if report_id is None:
            report_id = str(uuid.uuid4())[:8]
        
        title = report_data.get('title', 'Research Paper Analysis Report')
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))[:50]
        
        pdf_filename = f"report_{report_id}_{safe_title}.pdf".replace(' ', '_')
        docx_filename = f"report_{report_id}_{safe_title}.docx".replace(' ', '_')
        
        pdf_path = str(self.output_dir / pdf_filename)
        docx_path = str(self.output_dir / docx_filename)
        
        result = {}
        
        if REPORTLAB_AVAILABLE:
            try:
                self._generate_pdf(report_data, pdf_path)
                result['pdf_path'] = pdf_path
                logger.info(f"PDF report generated: {pdf_path}")
            except Exception as e:
                logger.error(f"PDF generation failed: {e}")
        
        if DOCX_AVAILABLE:
            try:
                self._generate_docx(report_data, docx_path)
                result['docx_path'] = docx_path
                logger.info(f"DOCX report generated: {docx_path}")
            except Exception as e:
                logger.error(f"DOCX generation failed: {e}")
        
        return result
    
    def _generate_pdf(self, report_data: Dict, output_path: str):
        """Generate PDF report using ReportLab."""
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm,
        )
        
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=20,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor('#1a365d'),
        )
        
        heading1_style = ParagraphStyle(
            'CustomH1',
            parent=styles['Heading1'],
            fontSize=14,
            spaceAfter=10,
            spaceBefore=15,
            textColor=colors.HexColor('#2c5282'),
        )
        
        heading2_style = ParagraphStyle(
            'CustomH2',
            parent=styles['Heading2'],
            fontSize=12,
            spaceAfter=8,
            spaceBefore=10,
            textColor=colors.HexColor('#2b6cb0'),
        )
        
        body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=6,
            alignment=TA_JUSTIFY,
            leading=14,
        )
        
        note_style = ParagraphStyle(
            'Note',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.grey,
        )
        
        small_style = ParagraphStyle(
            'Small',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.grey,
        )
        
        story = []
        papers = report_data.get('papers', [])
        summaries = report_data.get('summaries', {})
        comparison = report_data.get('comparison', {})
        gaps = report_data.get('research_gaps', [])
        
        # Title Page
        story.append(Spacer(1, 1*inch))
        story.append(Paragraph(report_data.get('title', 'Research Analysis Report'), title_style))
        story.append(Spacer(1, 0.3*inch))
        if report_data.get('author'):
            story.append(Paragraph(f"Prepared by: {report_data['author']}", body_style))
        story.append(Paragraph(f"Generated on: {self.generation_date}", body_style))
        story.append(Paragraph(f"Number of Papers Analyzed: {len(papers)}", body_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
        story.append(PageBreak())
        
        # 1. Executive Summary
        story.append(Paragraph("1. Executive Summary", heading1_style))
        exec_summary = report_data.get('executive_summary', '')
        if exec_summary:
            story.append(Paragraph(exec_summary, body_style))
        else:
            story.append(Paragraph(
                f"This report presents a comprehensive analysis of {len(papers)} research papers. "
                f"The analysis includes individual paper summaries, comparative analysis across key dimensions, "
                f"identification of research gaps, and synthesis of findings.",
                body_style
            ))
        story.append(Spacer(1, 0.2*inch))
        
        # 2. Papers List
        story.append(Paragraph("2. Research Papers Analyzed", heading1_style))
        for i, paper in enumerate(papers, 1):
            title = paper.get('title') or paper.get('metadata', {}).get('title') or 'Title not extracted'
            authors = paper.get('authors') or paper.get('metadata', {}).get('authors') or 'Not found in paper'
            year = paper.get('year') or paper.get('metadata', {}).get('year') or 'Not found in paper'
            story.append(Paragraph(f"{i}. {title}", heading2_style))
            story.append(Paragraph(f"Authors: {authors}", body_style))
            story.append(Paragraph(f"Year: {year}", body_style))
            story.append(Spacer(1, 0.1*inch))
        
        story.append(PageBreak())
        
        # 3. Individual Paper Summaries
        story.append(Paragraph("3. Individual Paper Summaries", heading1_style))
        for paper_id, paper_summaries in summaries.items():
            paper_meta = next((p for p in papers if p.get('id') == paper_id), {})
            ptitle = paper_meta.get('title') or paper_meta.get('metadata', {}).get('title') or 'Unknown Paper'
            
            story.append(Paragraph(ptitle, heading2_style))
            
            for s_type, s_data in paper_summaries.items():
                content = s_data.get('summary', '') if isinstance(s_data, dict) else str(s_data)
                if content:
                    story.append(Paragraph(f"<b>{s_type.upper()} Summary:</b>", body_style))
                    story.append(Paragraph(content[:1500], body_style))
                    story.append(Spacer(1, 0.1*inch))
            
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
            story.append(Spacer(1, 0.1*inch))
        
        story.append(PageBreak())
        
        # 4. Comparative Analysis
        story.append(Paragraph("4. Comparative Analysis", heading1_style))
        
        comparison_table = comparison.get('comparison_table', [])
        if comparison_table and papers:
            paper_titles = [
                (p.get('title') or p.get('metadata', {}).get('title') or 'Unknown')[:30]
                for p in papers[:5]
            ]
            
            header = ['Dimension'] + paper_titles
            table_data = [header]
            
            for row in comparison_table[:10]:
                dimension = row.get('dimension', '')
                values = row.get('values', [])
                row_data = [dimension]
                for v in values[:5]:
                    val = v.get('value', 'N/A')
                    row_data.append(str(val)[:100] if val else 'N/A')
                # Pad if needed
                while len(row_data) < len(header):
                    row_data.append('N/A')
                table_data.append(row_data)
            
            if len(table_data) > 1:
                col_widths = [3*cm] + [3.5*cm] * (len(header) - 1)
                table = Table(table_data, colWidths=col_widths, repeatRows=1)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c5282')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#ebf8ff')]),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('WORDWRAP', (0, 0), (-1, -1), True),
                ]))
                story.append(table)
                story.append(Spacer(1, 0.3*inch))
        
        story.append(PageBreak())
        
        # 5. Research Gaps
        story.append(Paragraph("5. Research Gaps and Future Directions", heading1_style))
        story.append(Paragraph(
            "Note: All gaps identified below are relative to the uploaded papers only.",
            note_style
        ))
        
        for i, gap in enumerate(gaps[:10], 1):
            story.append(Paragraph(f"5.{i} {gap.get('title', 'Research Gap')}", heading2_style))
            story.append(Paragraph(gap.get('description', ''), body_style))
            supporting = gap.get('supporting_papers', [])
            if supporting:
                story.append(Paragraph(
                    f"Referenced papers: {', '.join(supporting[:3])}",
                    small_style
                ))
            story.append(Spacer(1, 0.1*inch))
        
        story.append(PageBreak())
        
        # 6. Conclusion
        story.append(Paragraph("6. Conclusion", heading1_style))
        story.append(Paragraph(
            f"This automated analysis examined {len(papers)} research papers. "
            f"The analysis was conducted using traditional NLP (TF-IDF, TextRank), "
            f"deep learning (BART, T5), and semantic similarity (Sentence-BERT) techniques. "
            f"All findings are derived from the content of the uploaded papers. "
            f"Generated on {self.generation_date}.",
            body_style
        ))
        
        # Page numbers
        doc.build(story, onFirstPage=self._add_page_number, onLaterPages=self._add_page_number)
    
    def _add_page_number(self, canvas, doc):
        """Add page numbers to footer."""
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        page_num = canvas.getPageNumber()
        text = f"Page {page_num} | Research Paper Analysis Report | {self.generation_date}"
        canvas.drawCentredString(A4[0] / 2.0, 1*cm, text)
        canvas.restoreState()
    
    def _generate_docx(self, report_data: Dict, output_path: str):
        """Generate DOCX report using python-docx."""
        doc = Document()
        
        papers = report_data.get('papers', [])
        summaries = report_data.get('summaries', {})
        comparison = report_data.get('comparison', {})
        gaps = report_data.get('research_gaps', [])
        
        # Title
        title_para = doc.add_heading(report_data.get('title', 'Research Analysis Report'), 0)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        if report_data.get('author'):
            doc.add_paragraph(f"Prepared by: {report_data['author']}")
        doc.add_paragraph(f"Generated: {self.generation_date}")
        doc.add_paragraph(f"Papers Analyzed: {len(papers)}")
        doc.add_page_break()
        
        # Executive Summary
        doc.add_heading("1. Executive Summary", 1)
        exec_summary = report_data.get('executive_summary', '')
        doc.add_paragraph(exec_summary or (
            f"This report presents an automated analysis of {len(papers)} research papers "
            f"using Natural Language Processing and Deep Learning techniques."
        ))
        
        # Papers List
        doc.add_heading("2. Research Papers Analyzed", 1)
        for i, paper in enumerate(papers, 1):
            title = paper.get('title') or paper.get('metadata', {}).get('title') or 'Title not extracted'
            authors = paper.get('authors') or paper.get('metadata', {}).get('authors') or 'Not found in paper'
            year = paper.get('year') or paper.get('metadata', {}).get('year') or 'Not found in paper'
            
            doc.add_heading(f"{i}. {title}", 2)
            doc.add_paragraph(f"Authors: {authors}")
            doc.add_paragraph(f"Year: {year}")
        
        doc.add_page_break()
        
        # Individual Summaries
        doc.add_heading("3. Individual Paper Summaries", 1)
        for paper_id, paper_summaries in summaries.items():
            paper_meta = next((p for p in papers if p.get('id') == paper_id), {})
            ptitle = paper_meta.get('title') or paper_meta.get('metadata', {}).get('title') or 'Unknown Paper'
            doc.add_heading(ptitle, 2)
            
            for s_type, s_data in paper_summaries.items():
                content = s_data.get('summary', '') if isinstance(s_data, dict) else str(s_data)
                if content:
                    p = doc.add_paragraph()
                    p.add_run(f"{s_type.upper()} Summary: ").bold = True
                    p.add_run(content[:1500])
        
        doc.add_page_break()
        
        # Comparative Analysis Table
        doc.add_heading("4. Comparative Analysis", 1)
        comparison_table = comparison.get('comparison_table', [])
        
        if comparison_table and papers:
            paper_titles = [
                (p.get('title') or p.get('metadata', {}).get('title') or 'Unknown')[:25]
                for p in papers[:4]
            ]
            
            # Create table
            n_cols = min(len(papers) + 1, 5)
            table = doc.add_table(rows=1, cols=n_cols)
            table.style = 'Table Grid'
            
            # Header row
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = 'Dimension'
            for i, pt in enumerate(paper_titles[:n_cols-1], 1):
                hdr_cells[i].text = pt
            
            # Data rows
            for row in comparison_table[:10]:
                row_cells = table.add_row().cells
                row_cells[0].text = row.get('dimension', '')
                values = row.get('values', [])
                for i, v in enumerate(values[:n_cols-1], 1):
                    val = v.get('value', 'N/A')
                    row_cells[i].text = str(val)[:150] if val else 'N/A'
        
        doc.add_page_break()
        
        # Research Gaps
        doc.add_heading("5. Research Gaps and Future Directions", 1)
        doc.add_paragraph("Note: All gaps identified are relative to the uploaded papers only.")
        
        for i, gap in enumerate(gaps[:10], 1):
            doc.add_heading(f"5.{i} {gap.get('title', 'Research Gap')}", 2)
            doc.add_paragraph(gap.get('description', ''))
            supporting = gap.get('supporting_papers', [])
            if supporting:
                doc.add_paragraph(f"Supporting papers: {', '.join(supporting[:3])}")
        
        # Conclusion
        doc.add_heading("6. Conclusion", 1)
        doc.add_paragraph(
            f"This automated analysis examined {len(papers)} research papers using NLP and ML techniques. "
            f"Generated on {self.generation_date}."
        )
        
        doc.save(output_path)
