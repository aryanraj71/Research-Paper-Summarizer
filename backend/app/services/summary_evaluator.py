"""
Score a generated summary against a reference summary with ROUGE.

ROUGE is the standard automatic metric for summarization. Here the reference
is the paper's own abstract (written by its authors), and the summarizers are
given the paper body without the abstract, so the score says how closely each
model reproduces what the authors themselves considered the key content.

- ROUGE-1: overlap of single words
- ROUGE-2: overlap of word pairs (rewards fluent, on-topic phrasing)
- ROUGE-L: longest common word subsequence (rewards matching order)

Each is reported as an F1 score from 0 to 1. Words are lowercased and stemmed
(Porter) as in the reference ROUGE implementation.
"""
import re
from collections import Counter
from typing import Dict, List, Optional

try:
    from nltk.stem.porter import PorterStemmer
    _stemmer = PorterStemmer()
except ImportError:  # pragma: no cover - nltk is optional
    _stemmer = None

METRICS = ('rouge1', 'rouge2', 'rougeL')


def _tokens(text: str) -> List[str]:
    words = re.findall(r'[a-z0-9]+', (text or '').lower())
    if _stemmer is not None:
        words = [_stemmer.stem(w) if len(w) > 3 else w for w in words]
    return words


def _f1(overlap: int, candidate_total: int, reference_total: int) -> float:
    if overlap == 0 or candidate_total == 0 or reference_total == 0:
        return 0.0
    precision = overlap / candidate_total
    recall = overlap / reference_total
    return 2 * precision * recall / (precision + recall)


def _ngram_f1(candidate: List[str], reference: List[str], n: int) -> float:
    cand = Counter(tuple(candidate[i:i + n]) for i in range(len(candidate) - n + 1))
    ref = Counter(tuple(reference[i:i + n]) for i in range(len(reference) - n + 1))
    overlap = sum((cand & ref).values())
    return _f1(overlap, sum(cand.values()), sum(ref.values()))


def _lcs_length(a: List[str], b: List[str]) -> int:
    if not a or not b:
        return 0
    previous = [0] * (len(b) + 1)
    for x in a:
        current = [0]
        for j, y in enumerate(b, 1):
            current.append(previous[j - 1] + 1 if x == y else max(previous[j], current[j - 1]))
        previous = current
    return previous[-1]


def rouge_scores(candidate: str, reference: Optional[str]) -> Optional[Dict[str, float]]:
    """ROUGE-1/2/L F1 of candidate against reference, or None without a reference."""
    if not reference:
        return None
    cand, ref = _tokens(candidate), _tokens(reference)
    if not cand or not ref:
        return None
    return {
        'rouge1': round(_ngram_f1(cand, ref, 1), 4),
        'rouge2': round(_ngram_f1(cand, ref, 2), 4),
        'rougeL': round(_f1(_lcs_length(cand, ref), len(cand), len(ref)), 4),
    }
