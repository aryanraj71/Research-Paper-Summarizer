"""Text processing utilities."""
import re
from typing import List


def clean_text(text: str) -> str:
    """Remove excessive whitespace and non-printable characters.

    Args:
        text: Raw text string.

    Returns:
        Cleaned text string.
    """
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\x20-\x7E\n]", " ", text)
    return text.strip()


def split_into_chunks(text: str, chunk_size: int = 1000) -> List[str]:
    """Split *text* into word-count chunks of approximately *chunk_size* words.

    Args:
        text: Input text.
        chunk_size: Target number of words per chunk.

    Returns:
        List of text chunks.
    """
    words = text.split()
    chunks: List[str] = []
    current_chunk: List[str] = []
    current_size = 0
    for word in words:
        current_chunk.append(word)
        current_size += 1
        if current_size >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_size = 0
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks


def count_words(text: str) -> int:
    """Return the number of whitespace-separated words in *text*."""
    return len(text.split())


def truncate_text(text: str, max_chars: int = 2000) -> str:
    """Truncate *text* to at most *max_chars* characters, breaking on a word boundary.

    Args:
        text: Input text.
        max_chars: Maximum character length.

    Returns:
        Possibly truncated text.
    """
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + "..."


def extract_sentences(text: str) -> List[str]:
    """Split *text* into individual sentences.

    Args:
        text: Input text.

    Returns:
        List of non-trivial sentence strings.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if len(s.strip()) > 10]


def merge_summaries(summaries: List[str]) -> str:
    """Merge multiple chunk-level summaries into one coherent summary.

    Duplicate sentences (by their first 50 chars) are removed.

    Args:
        summaries: List of partial summary strings.

    Returns:
        A single merged summary string.
    """
    combined = " ".join(summaries)
    sentences = extract_sentences(combined)
    seen: set = set()
    unique_sentences: List[str] = []
    for sentence in sentences:
        key = sentence.lower()[:50]
        if key not in seen:
            seen.add(key)
            unique_sentences.append(sentence)
    return " ".join(unique_sentences)
