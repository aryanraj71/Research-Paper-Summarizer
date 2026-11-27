"""
Split a research paper PDF into its sections (Introduction, Method, ...).

Two strategies, tried in order:

1. GROBID (optional). If settings.GROBID_URL points at a running GROBID
   server, its TEI output gives very reliable sections. GROBID does not run
   natively on Windows, so this is off unless configured.
2. Layout analysis with PyMuPDF (default). Uses font size, weight and
   position on the page:
   - two-column pages are read left column first, then right column;
   - body text is the most common font size; footnotes, captions, table
     cells and running headers use other sizes and are dropped;
   - top-level headings are short bold lines in the font size used by
     standard headings such as "Introduction" or "References";
   - subsections are folded into their parent section.

Both return the same structure: the abstract text and an ordered list of
sections, each with its body as raw lines (layout) or paragraphs (GROBID).
Everything from the reference list onward, and acknowledgements, is dropped.
"""
import logging
import os
import re
import statistics
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    import pymupdf
except ImportError:  # older PyMuPDF releases only ship the "fitz" name
    import fitz as pymupdf  # type: ignore

_KNOWN_HEADINGS = re.compile(
    r'^(abstract|introduction|related work|background|conclusions?|references|'
    r'discussion|experiments?|results|acknowledge?ments?|method(s|ology)?|'
    r'conclusions? and future work|evaluation|experimental (setup|results))$',
    re.I,
)
_STOP_HEADINGS = re.compile(r'^(references|bibliography|appendix|appendices|supplementary)', re.I)
_SKIP_HEADINGS = re.compile(r'^acknowledge?ments?$', re.I)
_NUMBER_PREFIX = re.compile(r'^(?:(?:\d+(?:\.\d+)*|[IVX]+|[A-H])[.)]?\s+)')
_NUMBER_ONLY = re.compile(r'^(?:\d+(?:[.,]\d+)*|[IVX]+)\.?$')
_SUBSECTION_NUMBER = re.compile(r'^\d+\.\d+')
_NOT_HEADING = re.compile(r'^(table|figure|fig\.|algorithm|equation|eq\.|lemma|theorem|proof|definition|corollary)\b', re.I)


@dataclass
class _Line:
    text: str
    size: float
    bold: bool
    page: int
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass
class Section:
    title: str
    lines: List[str] = field(default_factory=list)       # layout: raw text lines
    paragraphs: List[str] = field(default_factory=list)  # GROBID: whole paragraphs
    # Indexes into lines / paragraphs where a subsection starts. Subsections
    # are not shown separately, but summaries spread their picks across them.
    breaks: List[int] = field(default_factory=list)

    def groups(self) -> List[List[str]]:
        """The section's lines (or paragraphs) split at subsection starts."""
        items = self.lines or self.paragraphs
        edges = [0] + [b for b in self.breaks if 0 < b < len(items)] + [len(items)]
        return [items[a:b] for a, b in zip(edges, edges[1:]) if items[a:b]]


@dataclass
class ParsedPaper:
    sections: List[Section]
    abstract: Optional[str]
    source: str  # 'grobid' | 'layout' | 'none'


# --------------------------------------------------------------------------- layout

def _is_bold(span: Dict[str, Any]) -> bool:
    font = span.get('font', '')
    return bool(span.get('flags', 0) & 16) or any(k in font for k in ('Bold', 'Medi', 'Black', 'Semibold', 'Heavy', '.B'))


def _join_spans(spans: List[Dict[str, Any]]) -> str:
    """Join spans, adding the space PDF generators sometimes encode as a gap."""
    text = ''
    previous = None
    for span in spans:
        piece = span['text']
        if previous is not None and text and not text.endswith(' ') and not piece.startswith(' '):
            gap = span['bbox'][0] - previous['bbox'][2]
            if gap > 0.15 * span['size']:
                text += ' '
        text += piece
        previous = span
    return re.sub(r'\s+', ' ', text).strip()


def _page_lines(page, page_no: int) -> List[_Line]:
    lines = []
    for block in page.get_text('dict')['blocks']:
        if block.get('type') != 0:
            continue
        for line in block['lines']:
            spans = [s for s in line['spans'] if s['text'].strip()]
            if not spans:
                continue
            text = _join_spans(spans)
            if not text:
                continue
            chars = sum(len(s['text'].strip()) for s in spans)
            size = sum(s['size'] * len(s['text'].strip()) for s in spans) / max(chars, 1)
            x0, y0, x1, y1 = line['bbox']
            lines.append(_Line(text, round(size, 1), all(_is_bold(s) for s in spans), page_no, x0, y0, x1, y1))
    return lines


def _reading_order(lines: List[_Line], width: float) -> List[_Line]:
    """Order a page's lines for reading, handling two-column layouts."""
    mid = width / 2
    margin = width * 0.04
    left, right, full = [], [], []
    for l in lines:
        centre = (l.x0 + l.x1) / 2
        if centre < mid and l.x1 <= mid + margin:
            left.append(l)
        elif centre >= mid and l.x0 >= mid - margin:
            right.append(l)
        else:
            full.append(l)
    two_column = len(left) >= 8 and len(right) >= 8
    if not two_column:
        return sorted(lines, key=lambda l: (round(l.y0), l.x0))

    full.sort(key=lambda l: l.y0)
    ordered: List[_Line] = []
    top = -1.0
    for boundary in full + [None]:
        bottom = boundary.y0 if boundary else float('inf')
        ordered += sorted((l for l in left if top <= l.y0 < bottom), key=lambda l: (l.y0, l.x0))
        ordered += sorted((l for l in right if top <= l.y0 < bottom), key=lambda l: (l.y0, l.x0))
        if boundary:
            ordered.append(boundary)
            top = boundary.y0
    return ordered


def _clean_heading(text: str) -> str:
    text = _NUMBER_PREFIX.sub('', text.strip()).strip(' .:')
    if text.isupper() and len(text) > 3:
        text = text.title()
    return text


def parse_with_layout(pdf_path: str) -> ParsedPaper:
    doc = pymupdf.open(pdf_path)
    try:
        lines: List[_Line] = []
        for page_no, page in enumerate(doc):
            page_lines = _page_lines(page, page_no)
            height = page.rect.height
            # Drop running headers/footers and page numbers in the margins.
            page_lines = [l for l in page_lines if height * 0.05 < l.y0 and l.y1 < height * 0.95 or len(l.text) > 60]
            lines += _reading_order(page_lines, page.rect.width)
    finally:
        doc.close()

    if not lines:
        return ParsedPaper([], None, 'none')

    size_chars = Counter()
    for l in lines:
        size_chars[l.size] += len(l.text)
    body_size = size_chars.most_common(1)[0][0]

    # Merge a number-only line ("1", "3.2") into the heading that follows it.
    merged: List[_Line] = []
    for l in lines:
        if merged and _NUMBER_ONLY.match(merged[-1].text) and merged[-1].page == l.page \
                and abs(merged[-1].y0 - l.y0) < 4 and len(l.text.split()) <= 12:
            number = merged.pop()
            l = _Line(f'{number.text} {l.text}', l.size, l.bold, l.page, number.x0, l.y0, l.x1, l.y1)
        merged.append(l)
    lines = merged

    def heading_like(l: _Line) -> bool:
        words = l.text.split()
        return (
            1 <= len(words) <= 12 and len(l.text) >= 3
            and not _NOT_HEADING.match(l.text)
            and not l.text.rstrip().endswith((',', ';'))
            and re.match(r'^[\dIVXA-H.\s]*[A-Z]', l.text) is not None
        )

    # The size of top-level headings = the size used by well-known headings.
    known_sizes = [
        l.size for l in lines
        if heading_like(l) and (l.bold or l.size > body_size + 1) and _KNOWN_HEADINGS.match(_clean_heading(l.text))
    ]
    if not known_sizes:
        return ParsedPaper([], None, 'none')
    section_size = statistics.mode(known_sizes)
    section_bold = sum(
        1 for l in lines if l.size == section_size and l.bold and _KNOWN_HEADINGS.match(_clean_heading(l.text))
    ) > 0

    def is_section_heading(l: _Line) -> bool:
        if not heading_like(l) or abs(l.size - section_size) > 0.35:
            return False
        if section_bold and not l.bold:
            return False
        if _SUBSECTION_NUMBER.match(l.text):
            return False
        return section_size > body_size + 0.5 or _KNOWN_HEADINGS.match(_clean_heading(l.text)) is not None

    def is_subheading(l: _Line) -> bool:
        return heading_like(l) and l.bold and (body_size - 0.5) <= l.size < section_size - 0.35 \
            and len(l.text.split()) <= 10 and not l.text.endswith('.')

    sections: List[Section] = []
    abstract_lines: List[str] = []
    current: Optional[Section] = None
    in_abstract = False
    started = False
    skipping = False

    for l in lines:
        if is_section_heading(l):
            title = _clean_heading(l.text)
            if _STOP_HEADINGS.match(title):
                break
            if title.lower() == 'abstract':
                in_abstract, started, current = True, True, None
                continue
            if not started and not _KNOWN_HEADINGS.match(title):
                continue  # title block / author names before the paper starts
            in_abstract = False
            started = True
            skipping = bool(_SKIP_HEADINGS.match(title))
            current = None if skipping else Section(title)
            if current:
                sections.append(current)
            continue
        if not started or skipping:
            continue
        if _NUMBER_ONLY.match(l.text):
            continue  # page numbers, stray subsection numbers, axis ticks
        if in_abstract:
            # Abstracts are often set a point smaller than the body.
            if abs(l.size - body_size) <= 1.6:
                abstract_lines.append(l.text)
            continue
        # Body text only: other sizes are captions, footnotes, tables, maths.
        if abs(l.size - body_size) > 0.8:
            continue
        if is_subheading(l):
            if _SKIP_HEADINGS.match(_clean_heading(l.text)):
                skipping, current = True, None  # acknowledgements set as a subheading
            elif current is not None and current.lines:
                current.breaks.append(len(current.lines))
            continue  # fold subsections into their parent section
        if current is not None:
            current.lines.append(l.text)

    sections = [s for s in sections if s.lines]
    abstract = ' '.join(abstract_lines).strip() or None
    return ParsedPaper(sections, abstract, 'layout' if len(sections) >= 2 else 'none')


# --------------------------------------------------------------------------- GROBID

_TEI = '{http://www.tei-c.org/ns/1.0}'


def _tei_text(element) -> str:
    """Text of a TEI element with citation markers (<ref type="bibr">) removed."""
    parts = [element.text or '']
    for child in element:
        if child.tag == f'{_TEI}ref' and child.get('type') in ('bibr', 'foot'):
            parts.append(child.tail or '')
        else:
            parts.append(_tei_text(child))
            parts.append(child.tail or '')
    return re.sub(r'\s+', ' ', ''.join(parts)).strip()


def parse_tei(tei_xml: str) -> ParsedPaper:
    """Turn GROBID TEI XML into sections. Subsections join the preceding numbered section."""
    import xml.etree.ElementTree as ET

    root = ET.fromstring(tei_xml)
    abstract_el = root.find(f'.//{_TEI}profileDesc/{_TEI}abstract')
    abstract = None
    if abstract_el is not None:
        abstract = ' '.join(_tei_text(p) for p in abstract_el.iter(f'{_TEI}p')).strip() or None

    body = root.find(f'.//{_TEI}text/{_TEI}body')
    sections: List[Section] = []
    if body is not None:
        for div in body.findall(f'{_TEI}div'):
            head = div.find(f'{_TEI}head')
            title = _tei_text(head) if head is not None else ''
            number = head.get('n', '') if head is not None else ''
            paragraphs = [_tei_text(p) for p in div.findall(f'{_TEI}p')]
            paragraphs = [p for p in paragraphs if p]
            if _STOP_HEADINGS.match(title) or _SKIP_HEADINGS.match(title):
                continue
            is_sub = bool(_SUBSECTION_NUMBER.match(number)) or (not number and not title)
            if is_sub and sections:
                sections[-1].breaks.append(len(sections[-1].paragraphs))
                sections[-1].paragraphs += paragraphs
            elif paragraphs:
                sections.append(Section(_clean_heading(title) or 'Untitled section', paragraphs=paragraphs))
    return ParsedPaper(sections, abstract, 'grobid' if len(sections) >= 2 else 'none')


def parse_with_grobid(pdf_path: str, url: str, timeout: float = 120.0) -> ParsedPaper:
    import httpx

    with open(pdf_path, 'rb') as fh:
        response = httpx.post(
            f"{url.rstrip('/')}/api/processFulltextDocument",
            files={'input': (os.path.basename(pdf_path), fh, 'application/pdf')},
            data={'consolidateHeader': '0', 'consolidateCitations': '0'},
            timeout=timeout,
        )
    response.raise_for_status()
    return parse_tei(response.text)


# --------------------------------------------------------------------------- entry

def parse_sections(pdf_path: str, grobid_url: Optional[str] = None) -> ParsedPaper:
    """Best available section split of a PDF; source 'none' means it failed."""
    if grobid_url:
        try:
            parsed = parse_with_grobid(pdf_path, grobid_url)
            if parsed.source == 'grobid':
                return parsed
            logger.warning("GROBID returned fewer than 2 sections; using layout analysis instead")
        except Exception as e:
            logger.warning(f"GROBID unavailable ({e}); using layout analysis instead")
    try:
        return parse_with_layout(pdf_path)
    except Exception as e:
        logger.warning(f"Layout section parsing failed: {e}")
        return ParsedPaper([], None, 'none')
