"""
Build a PDF of a paper's summaries.

- One summary: portrait page with the model, its ROUGE scores and the text.
- Several summaries: landscape pages with a score table, then the summaries
  side by side in columns, one column per model.
"""
import io
import os
from datetime import datetime
from typing import List, Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

SCORE_NOTE = (
    "Scores compare each model's overview with the paper's own abstract, which the summarizers did not see: "
    "ROUGE F1 from 0 to 1, higher is better. ROUGE-1 counts shared words, ROUGE-2 shared word pairs, and "
    "ROUGE-L the longest shared word sequence. Extractive methods (TF-IDF, TextRank) copy sentences "
    "from the paper; abstractive models (BART, T5) write new sentences."
)

_FONT = None


def _font() -> str:
    """Use a TrueType font with Greek and math letters when one is available."""
    global _FONT
    if _FONT:
        return _FONT
    _FONT = 'Helvetica'
    for name, regular, bold in (
        ('Arial', r'C:\Windows\Fonts\arial.ttf', r'C:\Windows\Fonts\arialbd.ttf'),
        ('DejaVuSans', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
        ('Arial', '/Library/Fonts/Arial.ttf', '/Library/Fonts/Arial Bold.ttf'),
    ):
        if not os.path.exists(regular):
            continue
        try:
            pdfmetrics.registerFont(TTFont(name, regular))
            bold_name = name
            if os.path.exists(bold):
                bold_name = f'{name}-Bold'
                pdfmetrics.registerFont(TTFont(bold_name, bold))
            # Lets <b> markup inside paragraphs switch to the bold face.
            registerFontFamily(name, normal=name, bold=bold_name, italic=name, boldItalic=bold_name)
            _FONT = name
            break
        except Exception:
            continue
    return _FONT


def _styles(font: str):
    base = getSampleStyleSheet()
    return {
        'title': ParagraphStyle('t', parent=base['Title'], fontName=font, fontSize=17, leading=21, alignment=TA_LEFT),
        'sub': ParagraphStyle('s', parent=base['Normal'], fontName=font, fontSize=9.5, textColor=colors.HexColor('#475569')),
        'h': ParagraphStyle('h', parent=base['Heading2'], fontName=font, fontSize=12.5, spaceBefore=10, spaceAfter=4),
        'section': ParagraphStyle('sec', parent=base['Heading3'], fontName=font, fontSize=11.5, spaceBefore=12, spaceAfter=4,
                                  textColor=colors.HexColor('#0f172a')),
        'body': ParagraphStyle('b', parent=base['Normal'], fontName=font, fontSize=10.5, leading=15, spaceAfter=6),
        'col_body': ParagraphStyle('cb', parent=base['Normal'], fontName=font, fontSize=9, leading=12.5, spaceAfter=5),
        'col_bullet': ParagraphStyle('cbl', parent=base['Normal'], fontName=font, fontSize=9, leading=12.5,
                                     spaceAfter=4, leftIndent=9, bulletIndent=0),
        'bullet': ParagraphStyle('bl', parent=base['Normal'], fontName=font, fontSize=10.5, leading=15,
                                 spaceAfter=5, leftIndent=12, bulletIndent=0),
        'col_head': ParagraphStyle('ch', parent=base['Normal'], fontName=font, fontSize=10, leading=13, textColor=colors.white),
        'cell': ParagraphStyle('c', parent=base['Normal'], fontName=font, fontSize=9, leading=11),
        'note': ParagraphStyle('n', parent=base['Normal'], fontName=font, fontSize=8, leading=10.5, textColor=colors.HexColor('#64748b')),
    }


def _fmt(scores: Optional[dict], key: str) -> str:
    return f"{scores[key]:.3f}" if scores and key in scores else 'n/a'


def _score_table(summaries, st, width: float) -> Table:
    best = {}
    for key in ('rouge1', 'rouge2', 'rougeL'):
        values = [s.scores[key] for s in summaries if s.scores]
        best[key] = max(values) if values else None

    rows = [[Paragraph(f'<b>{h}</b>', st['cell']) for h in ('Model', 'Type', 'ROUGE-1', 'ROUGE-2', 'ROUGE-L', 'Words')]]
    for s in summaries:
        cells = [escape(s.label), s.kind.capitalize()]
        for key in ('rouge1', 'rouge2', 'rougeL'):
            text = _fmt(s.scores, key)
            if s.scores and len(summaries) > 1 and s.scores[key] == best[key]:
                text = f'<b>{text}</b>'
            cells.append(text)
        cells.append(str(s.word_count))
        rows.append([Paragraph(c, st['cell']) for c in cells])

    widths = [0.22, 0.18, 0.15, 0.15, 0.15, 0.15]
    table = Table(rows, colWidths=[w * width for w in widths], hAlign='LEFT')
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    return table


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 7.5)
    canvas.setFillColor(colors.HexColor('#94a3b8'))
    canvas.drawString(doc.leftMargin, 0.9 * cm, f"Research Paper Summarizer  |  generated {datetime.now():%d %b %Y %H:%M}")
    canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, 0.9 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _blocks(summary) -> list:
    """[(title, sentences)] in reading order: the overview, then each section."""
    overview = getattr(summary, 'overview', None) or summary.sentences
    blocks = [('Overview', overview)] if overview else []
    for section in getattr(summary, 'sections', None) or []:
        if section.get('sentences'):
            blocks.append((section['title'], section['sentences']))
    return blocks


def _block_titles(summaries) -> list:
    """Every block title across the summaries, in reading order."""
    titles: list = []
    for s in summaries:
        for title, _ in _blocks(s):
            if title not in titles:
                titles.append(title)
    return titles


def build_summary_pdf(paper_title: str, summaries: List) -> bytes:
    """Render the given SummaryResponse objects for one paper into PDF bytes."""
    font = _font()
    st = _styles(font)
    multiple = len(summaries) > 1
    pagesize = landscape(A4) if multiple else A4
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=pagesize,
        leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm,
        title=f"Summary - {paper_title}",
    )
    width = pagesize[0] - doc.leftMargin - doc.rightMargin
    frame_height = pagesize[1] - doc.topMargin - doc.bottomMargin

    heading = 'Summary comparison' if multiple else f'{summaries[0].label} summary'
    story = [
        Paragraph(escape(heading), st['title']),
        Paragraph(f'<b>Paper:</b> {escape(paper_title)}', st['body']),
    ]
    if not multiple:
        s = summaries[0]
        story.append(Paragraph(f'{escape(s.kind.capitalize())} summarization  |  {escape(s.model_name)}  |  '
                               f'{s.word_count} words in total', st['sub']))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Overview scores against the paper's abstract", st['h']))
    story.append(_score_table(summaries, st, min(width, 17 * cm)))
    story.append(Spacer(1, 4))
    story.append(Paragraph(SCORE_NOTE, st['note']))

    if not multiple:
        s = summaries[0]
        extractive = s.kind.lower() == 'extractive'
        for title, sentences in _blocks(s):
            story.append(Paragraph(escape(title), st['h']))
            if extractive:
                for sentence in sentences:
                    story.append(Paragraph(escape(sentence), st['bullet'], bulletText='•'))
            else:
                story.append(Paragraph(escape(' '.join(sentences)), st['body']))
    else:
        story.append(Paragraph('Summaries side by side, section by section', st['h']))
        col_width = width / len(summaries)
        per_model = [dict(_blocks(s)) for s in summaries]
        for title in _block_titles(summaries):
            # One small table per section: a row naming the models, then their
            # summaries of this section next to each other. The name row is
            # repeated if the section continues on the next page.
            header = [Paragraph(f'<b>{escape(s.label)}</b> <font size="7.5">({escape(s.kind)})</font>', st['col_head'])
                      for s in summaries]
            cells = []
            for blocks, s in zip(per_model, summaries):
                sentences = blocks.get(title)
                if not sentences:
                    cells.append([Paragraph('<i>Not covered</i>', st['col_body'])])
                elif s.kind.lower() == 'extractive':
                    cells.append([Paragraph(escape(x), st['col_bullet'], bulletText='•') for x in sentences])
                else:
                    cells.append([Paragraph(escape(' '.join(sentences)), st['col_body'])])
            # Split a section across pages only when it is taller than a page;
            # otherwise move it whole, which avoids empty table slivers.
            probe = Table([header, cells], colWidths=[col_width] * len(summaries))
            too_tall = probe.wrap(width, frame_height)[1] > frame_height - 2 * cm
            table = Table([header, cells], colWidths=[col_width] * len(summaries), repeatRows=1,
                          splitInRow=1 if too_tall else 0)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#94a3b8')),
                ('LINEAFTER', (0, 0), (-2, -1), 0.8, colors.HexColor('#94a3b8')),
                ('LEFTPADDING', (0, 0), (-1, -1), 7),
                ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                ('TOPPADDING', (0, 0), (-1, 0), 3),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 3),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
            ]))
            heading = Paragraph(escape(title), st['section'])
            if too_tall:
                story += [CondPageBreak(5 * cm), heading, table]
            else:
                story.append(KeepTogether([heading, table]))  # heading never stranded at a page foot

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
