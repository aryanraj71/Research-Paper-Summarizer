"""
Turn raw PDF text into clean prose that is safe to summarize.

Text extracted from a research PDF mixes real sentences with things that make
a summary unreadable: title/author blocks, footnotes, page numbers, equations,
table cells, figure captions and the reference list. The helpers here keep only
well-formed body sentences, and separately recover the paper's abstract so it
can be used as the reference when scoring a generated summary.
"""
import re
import unicodedata
from typing import List, Optional

try:
    from nltk.tokenize import sent_tokenize
    NLTK_AVAILABLE = True
except ImportError:  # pragma: no cover - nltk is optional
    NLTK_AVAILABLE = False

_INTRO_HEADING = re.compile(r'^\s*(?:\d+\.?|I\.?)?\s*introduction\s*$', re.I)
_ABSTRACT_HEADING = re.compile(r'^\s*abstract\s*$', re.I)
_END_HEADING = re.compile(
    r'^\s*(?:\d+\.?|[IVX]+\.?)?\s*(references|bibliography|acknowledge?ments?)\s*$', re.I
)
_NOISE = re.compile(
    r'https?://|www\.|@|arxiv|\bdoi\b|©|copyright|all rights reserved'
    r'|\bwe (?:would (?:also )?like to )?thank\b|\bfunded by\b|\bfunding\b|\bgrants?\b',
    re.I,
)
_CAPTION = re.compile(r'^(figure|fig\.|table|algorithm|equation|eq\.|listing)\s*\d', re.I)
_NUMERIC_CITATION = re.compile(r'\s*\[\d+(?:\s*[,;\-]\s*\d+)*\]')
# "(Lin, 2004)", "(See et al., 2017)", "(Brin and Page, 1998; Hermann et al., 2015a)"
_CITE_AUTHOR = r"[A-Z][A-Za-z'\-]+(?:\s+(?:et al\.?|(?:and|&)\s+[A-Z][A-Za-z'\-]+))?"
_CITE_ONE = _CITE_AUTHOR + r",?\s+\d{4}[a-z]?(?:,\s*\d{4}[a-z]?)*"
_AUTHOR_YEAR_CITATION = re.compile(r'\s*\((?:e\.g\.,?\s*|see\s+)?' + _CITE_ONE + r'(?:\s*;\s*' + _CITE_ONE + r')*\)')
_MATH_CHARS = set('=∑∏∫√≤≥∈∉∼≈∇∂∞±×÷‖←→⇒⇔∀∃∪∩⊂⊆|^_{}\\<>')
_SENTENCE_END = ('.', '!', '?', '."', '.)', '?"')

MIN_SENTENCE_WORDS = 8
MAX_SENTENCE_WORDS = 40

# A sentence tokenizer often splits after these; the next piece is rejoined.
_ABBREVIATION_END = re.compile(r'(?:\bet al|\bi\.e|\be\.g|\bcf|\bvs|\bFig|\bEq|\bSec|\bresp|\bapprox)\.$')
_LABEL_START = re.compile(r'^(?:\S+\s+){0,3}\S*:')        # "Article: ...", "PEGASUS: Pre-training ..."
_SHOUTING = re.compile(r'\b[A-Z]{2,}\s+[A-Z]{3,}\b')        # "INVITATION ONLY" from figures


def normalize_text(text: str) -> str:
    """Expand ligatures (ﬁ -> fi) and replace typographic quotes and dashes."""
    text = unicodedata.normalize('NFKC', text or '')
    for src, dst in (('“', '"'), ('”', '"'), ('‘', "'"), ('’', "'"),
                     ('–', '-'), ('—', ' - '), ('­', ''), ('−', '-')):
        text = text.replace(src, dst)
    return text


def _is_prose_line(line: str) -> bool:
    """A full-width line of running text, as opposed to a table cell or equation."""
    if len(line) < 30:
        return False
    if sum(c.isalpha() for c in line) / len(line) < 0.65:
        return False
    words = line.split()
    if len(words) < 5:
        return False
    if _is_heading_line(line, words):
        return False
    wordlike = sum(1 for w in words if re.fullmatch(r"[\"'(]*[A-Za-z][A-Za-z'\-]*[.,;:!?)\"']*", w))
    return wordlike / len(words) >= 0.7


def _is_heading_line(line: str, words: List[str]) -> bool:
    """A Title Case section heading, e.g. "Identity Mapping by Shortcuts"."""
    if len(words) > 9 or line.endswith(('.', ',', ';', ':')):
        return False
    significant = [w for w in words if len(w) > 3]
    if len(significant) < 2:
        return False
    return sum(w[0].isupper() for w in significant) / len(significant) >= 0.75


def _join_lines(lines: List[str]) -> str:
    """Join wrapped lines, re-attaching words hyphenated across a line break."""
    out = ''
    for line in lines:
        if out.endswith('-') and line[:1].islower():
            out = out[:-1] + line
        elif out:
            out += ' ' + line
        else:
            out = line
    return out


def _body_segments(lines: List[str]) -> List[str]:
    """
    Group consecutive prose lines into segments. Anything dropped between two
    lines (an equation, table, heading, footnote, page number) ends the segment,
    so a sentence interrupted by such material is never stitched back together
    into something misleading.
    """
    segments: List[str] = []
    current: List[str] = []
    for raw in lines:
        line = raw.strip()
        keep = _is_prose_line(line)
        if not keep and current and line:
            # The short last line of a paragraph, e.g. "process."
            ends_sentence = line.endswith(('.', '!', '?'))
            mostly_letters = sum(c.isalpha() for c in line) / len(line) >= 0.65
            previous_open = not current[-1].endswith(('.', '!', '?'))
            keep = ends_sentence and mostly_letters and previous_open
        if keep:
            current.append(line)
        elif current:
            segments.append(_join_lines(current))
            current = []
    if current:
        segments.append(_join_lines(current))
    return segments


def split_sentences(text: str) -> List[str]:
    pieces = None
    if NLTK_AVAILABLE:
        try:
            pieces = sent_tokenize(text)
        except Exception:
            pieces = None
    if pieces is None:
        pieces = re.split(r'(?<=[.!?])\s+', text)

    sentences: List[str] = []
    for piece in (p.strip() for p in pieces):
        if not piece:
            continue
        if sentences and _ABBREVIATION_END.search(sentences[-1]):
            sentences[-1] = f'{sentences[-1]} {piece}'   # split after "et al." etc.
        else:
            sentences.append(piece)
    return sentences


def is_readable_sentence(sentence: str) -> bool:
    """True for a complete, plain-language sentence a reader can follow."""
    words = sentence.split()
    if not MIN_SENTENCE_WORDS <= len(words) <= MAX_SENTENCE_WORDS:
        return False
    if not sentence[0].isupper() or not sentence.endswith(_SENTENCE_END):
        return False
    if _ABBREVIATION_END.search(sentence):
        return False
    if _NOISE.search(sentence) or _CAPTION.match(sentence):
        return False
    if _LABEL_START.match(sentence) or _SHOUTING.search(sentence):
        return False
    if any(c in _MATH_CHARS for c in sentence):
        return False
    if sum(1 for c in sentence if ord(c) > 127) > 2:
        return False

    compact = sentence.replace(' ', '')
    if sum(c.isdigit() for c in compact) / len(compact) > 0.12:
        return False
    if sum(c.isalpha() for c in compact) / len(compact) < 0.78:
        return False

    wordlike = sum(1 for w in words if re.fullmatch(r"[\"'(]*[A-Za-z][A-Za-z'\-/]*[.,;:!?)\"']*", w))
    if wordlike / len(words) < 0.75:
        return False
    # Many one-letter tokens means leftover maths ("x", "G", "D", "p").
    singles = sum(1 for w in words if len(w.strip('.,;:()')) == 1 and w.lower().strip('.,;:()') not in ('a', 'i'))
    return singles / len(words) <= 0.12


def clean_body_sentences(full_text: str, abstract: Optional[str] = None) -> List[str]:
    """
    Return the readable sentences of a paper's body, in document order.

    The title block, the abstract, the reference list and everything after it
    are excluded. The abstract is left out on purpose: it is the reference the
    generated summaries are scored against, so the models must not see it.
    """
    lines = normalize_text(full_text).split('\n')
    n = len(lines)

    start = 0
    for i, line in enumerate(lines[: max(1, int(n * 0.4))]):
        if _INTRO_HEADING.match(line):
            start = i + 1
            break

    end = n
    for i in range(n - 1, int(n * 0.4), -1):
        if _END_HEADING.match(lines[i]):
            end = i  # keep scanning upward: acknowledgements sit above references
    body_lines = lines[start:end]

    return _readable_sentences(_body_segments(body_lines), _abstract_keys(abstract), set())


def sentences_from_lines(lines: List[str], abstract: Optional[str] = None, seen: Optional[set] = None) -> List[str]:
    """Readable sentences from the raw text lines of one section (layout parser)."""
    normalized = [normalize_text(l) for l in lines]
    return _readable_sentences(_body_segments(normalized), _abstract_keys(abstract), seen if seen is not None else set())


def sentences_from_paragraphs(paragraphs: List[str], abstract: Optional[str] = None, seen: Optional[set] = None) -> List[str]:
    """Readable sentences from whole paragraphs of one section (GROBID)."""
    normalized = [re.sub(r'\s+', ' ', normalize_text(p)) for p in paragraphs]
    return _readable_sentences(normalized, _abstract_keys(abstract), seen if seen is not None else set())


def _abstract_keys(abstract: Optional[str]) -> set:
    return {_sentence_key(s) for s in split_sentences(abstract)} if abstract else set()


def strip_citations(sentence: str) -> str:
    """Remove bracketed citations: "[3, 4]" and "(Lin, 2004; See et al., 2017)"."""
    sentence = _NUMERIC_CITATION.sub('', sentence)
    sentence = _AUTHOR_YEAR_CITATION.sub('', sentence)
    return re.sub(r'\s+([.,;:])', r'\1', re.sub(r'\s+', ' ', sentence)).strip()


def _readable_sentences(segments: List[str], exclude: set, seen: set) -> List[str]:
    sentences: List[str] = []
    for segment in segments:
        for sentence in split_sentences(segment):
            sentence = strip_citations(sentence)
            if not sentence or not is_readable_sentence(sentence):
                continue
            key = _sentence_key(sentence)
            if key in seen or key in exclude:
                continue
            seen.add(key)
            sentences.append(sentence)
    return sentences


def _sentence_key(sentence: str) -> str:
    return re.sub(r'[^a-z0-9]+', '', sentence.lower())


def clean_abstract(full_text: str, stored_abstract: Optional[str] = None) -> Optional[str]:
    """
    Return the paper's abstract as one clean paragraph, or None if it cannot be
    found. Prefers the abstract captured at upload time and falls back to the
    text between the "Abstract" and "Introduction" headings.
    """
    candidate = stored_abstract
    if not candidate:
        lines = normalize_text(full_text).split('\n')
        head = lines[: max(1, int(len(lines) * 0.4))]
        begin = next((i for i, l in enumerate(head) if _ABSTRACT_HEADING.match(l)), None)
        stop = next((i for i, l in enumerate(head) if _INTRO_HEADING.match(l)), None)
        if begin is not None and stop is not None and stop > begin:
            candidate = '\n'.join(head[begin + 1:stop])
    if not candidate:
        return None

    lines = [l.strip() for l in normalize_text(candidate).split('\n') if l.strip()]
    text = re.sub(r'\s+', ' ', _join_lines(lines)).strip()
    words = len(text.split())
    return text if 30 <= words <= 600 else None
