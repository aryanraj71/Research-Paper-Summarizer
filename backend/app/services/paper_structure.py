"""
Turn a stored paper into the input every summarizer works from: its abstract
(the scoring reference) and its body as readable sentences grouped by section.
"""
import math
import os
from dataclasses import dataclass, field
from typing import List, Optional

from app.config import settings
from app.services.section_parser import parse_sections
from app.utils.paper_text import (
    clean_abstract,
    clean_body_sentences,
    sentences_from_lines,
    sentences_from_paragraphs,
)

# Used when a paper's sections cannot be detected: the body is split into
# consecutive parts of about this many sentences.
FALLBACK_PART_SENTENCES = 25


@dataclass
class DocSection:
    title: str
    sentences: List[str]
    # Subsection index of each sentence (same length as sentences), so a
    # summary can spread its picks over every subsection.
    groups: List[int] = field(default_factory=list)

    def __post_init__(self):
        if len(self.groups) != len(self.sentences):
            self.groups = [0] * len(self.sentences)


@dataclass
class PaperDocument:
    sections: List[DocSection]
    abstract: Optional[str]
    source: str  # 'grobid' | 'layout' | 'fallback'

    @property
    def all_sentences(self) -> List[str]:
        return [s for section in self.sections for s in section.sentences]


def build_paper_document(full_text: str, stored_abstract: Optional[str], pdf_path: Optional[str]) -> PaperDocument:
    parsed = None
    if pdf_path and os.path.exists(pdf_path):
        parsed = parse_sections(pdf_path, settings.GROBID_URL or None)

    layout_abstract = parsed.abstract if parsed and parsed.abstract else None
    abstract = clean_abstract(full_text or '', layout_abstract or stored_abstract)

    sections: List[DocSection] = []
    if parsed and parsed.source != 'none':
        seen: set = set()
        for section in parsed.sections:
            sentences: List[str] = []
            groups: List[int] = []
            for index, chunk in enumerate(section.groups()):
                if section.lines:
                    found = sentences_from_lines(chunk, abstract, seen)
                else:
                    found = sentences_from_paragraphs(chunk, abstract, seen)
                sentences += found
                groups += [index] * len(found)
            if sentences:
                sections.append(DocSection(section.title, sentences, groups))

    if len(sections) >= 2:
        return PaperDocument(sections, abstract, parsed.source)

    # No usable headings: keep document order, split into equal parts.
    sentences = clean_body_sentences(full_text or '', abstract)
    parts = max(1, min(6, round(len(sentences) / FALLBACK_PART_SENTENCES)))
    size = math.ceil(len(sentences) / parts) if sentences else 0
    sections = [
        DocSection(f'Part {i + 1} of {parts}', sentences[i * size:(i + 1) * size])
        for i in range(parts)
        if sentences[i * size:(i + 1) * size]
    ]
    return PaperDocument(sections, abstract, 'fallback')
