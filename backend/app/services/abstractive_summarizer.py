"""
Abstractive summarization with Hugging Face Transformer models (BART, T5).

A research paper is far longer than these models can read at once (BART: 1024
tokens, T5: 512), so the cleaned body is packed into chunks of whole sentences
that fit the model, each chunk is summarized, and the chunk summaries are
joined in document order. Models are loaded lazily, once, and shared between
requests; generation is serialized so two requests never load or run a model
at the same time (which would double memory use on a CPU-only machine).
"""
import gc
import logging
import os
import re
import threading
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_model_cache: Dict[str, Any] = {}
_model_lock = threading.Lock()

# None until the first load attempt, then True/False.
TRANSFORMERS_AVAILABLE: Optional[bool] = None

MODEL_SPECS = {
    'bart': {'input_tokens': 1000, 'prefix': ''},
    't5': {'input_tokens': 500, 'prefix': 'summarize: '},
}


def _get_model(model_name: str):
    """Load and cache (tokenizer, model) for a seq2seq checkpoint."""
    global TRANSFORMERS_AVAILABLE
    if model_name in _model_cache:
        return _model_cache[model_name]
    if _model_cache:
        # Keep one transformer in memory at a time: BART (~1.6 GB) and T5
        # (~0.9 GB) together can exhaust memory on an 8 GB machine.
        logger.info(f"Unloading {', '.join(_model_cache)} to make room for {model_name}")
        _model_cache.clear()
        gc.collect()
    try:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        torch.set_num_threads(max(1, os.cpu_count() or 1))
        logger.info(f"Loading model: {model_name} (the first load can take a few minutes)")
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        model.eval()
        if torch.cuda.is_available():
            model = model.to('cuda')
        TRANSFORMERS_AVAILABLE = True
        _model_cache[model_name] = (tokenizer, model)
        logger.info(f"Model {model_name} loaded")
        return _model_cache[model_name]
    except Exception as e:
        TRANSFORMERS_AVAILABLE = False
        logger.warning(f"Failed to load model {model_name}: {e}. Using extractive fallback.")
        return None


_STOP_WORDS = None

# News-reporting habits picked up from CNN/DailyMail training data.
_NEWS_STYLE = re.compile(
    r"\b(?:he|she|they|it)\s+(?:says|said|adds|added|writes|wrote|tells|told)\b|\bcnn\b|\bdaily ?mail\b",
    re.I,
)


def _content_words(text: str) -> List[str]:
    global _STOP_WORDS
    if _STOP_WORDS is None:
        try:
            from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
            _STOP_WORDS = set(ENGLISH_STOP_WORDS)
        except ImportError:
            _STOP_WORDS = set()
    return [w for w in re.findall(r'[a-z0-9]+', text.lower()) if len(w) > 2 and w not in _STOP_WORDS]


def _vocabulary(text: str) -> set:
    words = set(_content_words(text))
    return words | {w.rstrip('s') for w in words}


def _is_supported(sentence: str, source_vocabulary: set, threshold: float = 0.7) -> bool:
    """
    Faithfulness check: most content words of a generated sentence must occur
    in the text it was generated from. News-trained models (bart-large-cnn,
    t5-base) sometimes invent names or facts when the input is unusual, e.g.
    "CNN's John Sutter analyzes ..." for a section full of equations.
    """
    if _NEWS_STYLE.search(sentence):
        return False
    words = _content_words(sentence)
    if not words:
        return False
    hits = sum(1 for w in words if w in source_vocabulary or w.rstrip('s') in source_vocabulary)
    return hits / len(words) >= threshold


def _tidy(text: str) -> List[str]:
    """Split generated text into clean, complete, capitalized sentences."""
    text = re.sub(r'\s+', ' ', text or '').strip()
    text = re.sub(r'\s+([.,;:!?])', r'\1', text)
    text = re.sub(r'\.{2,}', '.', text)
    pieces = re.split(r'(?<=[.!?])\s+', text)
    sentences = []
    for piece in pieces:
        piece = piece.strip(' -')
        if len(piece.split()) < 4:
            continue
        if not piece.endswith(('.', '!', '?')):
            continue  # an unfinished sentence cut off by the length limit
        sentences.append(piece[0].upper() + piece[1:])
    return sentences


class AbstractiveSummarizer:
    """Abstractive summarization using BART and T5 transformer models."""

    def __init__(self, bart_model_name: str = "facebook/bart-large-cnn", t5_model_name: str = "t5-base"):
        self.bart_model_name = bart_model_name
        self.t5_model_name = t5_model_name

    # ------------------------------------------------------------------ public

    def summarize_sentences(
        self,
        sentences: List[str],
        method: str = 'bart',
        max_length: int = 300,
        min_length: int = 100,
        num_beams: int = 4,
    ) -> Dict[str, Any]:
        """
        Summarize a cleaned list of body sentences with BART or T5.

        max_length / min_length are the target size of the whole summary in
        model tokens (roughly 0.75 words each); they are shared across chunks.
        """
        model_name = self._model_name(method)
        sentences = [s for s in sentences if s and s.strip()]
        if not sentences:
            return {'summary': '', 'sentences': [], 'method': method, 'model': model_name}

        with _model_lock:
            loaded = _get_model(model_name)
            if loaded is None:
                return self._fallback(sentences, method)
            summary_sentences, chunks = self._run(loaded, method, sentences, max_length, min_length, num_beams)

        if not summary_sentences:
            return self._fallback(sentences, method)
        return {
            'summary': ' '.join(summary_sentences),
            'sentences': summary_sentences,
            'method': method,
            'model': model_name,
            'chunks_processed': chunks,
            'num_sentences': len(summary_sentences),
        }

    # Summary length as a share of each section's length (in tokens).
    DETAIL_RATIOS = {'brief': 0.2, 'standard': 0.3, 'detailed': 0.45}

    def summarize_sections(
        self,
        sections: List[Any],
        method: str = 'bart',
        detail: str = 'standard',
        overview_words: int = 180,
    ) -> Dict[str, Any]:
        """
        Summarize each section in the model's own words, sized in proportion to
        the section, then write a short overview from those section summaries.

        `sections` are objects with .title and .sentences. Returns
        {'overview': [...], 'sections': [{'title', 'sentences'}], ...}.
        """
        model_name = self._model_name(method)
        ratio = self.DETAIL_RATIOS.get(detail, self.DETAIL_RATIOS['standard'])
        with _model_lock:
            loaded = _get_model(model_name)
            if loaded is None:
                return {
                    'overview': [s for sec in sections for s in sec.sentences][:5],
                    'sections': [{'title': sec.title, 'sentences': sec.sentences[:3]} for sec in sections],
                    'method': f'{method}_fallback_extractive',
                    'model': 'none',
                    'note': f'{method.upper()} model not available; showing sentences from the paper instead.',
                }

            results = []
            chunks_total = 0
            for sec in sections:
                tokens = sum(len(s.split()) for s in sec.sentences) * 1.35
                target = int(max(60, min(600, tokens * ratio)))
                # Beam search with 2 beams: close to 4-beam quality at about half the CPU time.
                summary, chunks = self._run(loaded, method, sec.sentences, int(target * 1.5), int(target * 0.8), 2)
                chunks_total += chunks
                results.append({'title': sec.title, 'sentences': summary})

            section_sentences = [s for r in results for s in r['sentences']]
            overview_tokens = int(max(80, min(320, overview_words * 1.35)))
            overview, chunks = self._run(
                loaded, method, section_sentences, int(overview_tokens * 1.4), int(overview_tokens * 0.8), 3
            )
            chunks_total += chunks

        return {
            'overview': overview,
            'sections': results,
            'method': method,
            'model': model_name,
            'chunks_processed': chunks_total,
        }

    def _run(self, loaded, method: str, sentences: List[str], max_length: int, min_length: int, num_beams: int):
        """Generate for a list of sentences; returns (tidy sentences, chunk count). Caller holds the lock."""
        tokenizer, model = loaded
        spec = MODEL_SPECS['bart' if method == 'bart' else 't5']
        sentences = [s for s in sentences if s and s.strip()]
        if not sentences:
            return [], 0
        chunks = self._pack_chunks(sentences, tokenizer, spec['input_tokens'] - 20)
        per_chunk_max = max(40, min(256, max_length // len(chunks)))
        per_chunk_min = max(10, min(per_chunk_max - 10, min_length // len(chunks)))

        seen = set()
        result: List[str] = []
        for chunk in chunks:
            input_tokens = len(tokenizer.encode(chunk, add_special_tokens=False))
            # Never ask for more than the input holds: short inputs make the
            # model pad its output with repetition or invented text.
            chunk_max = max(20, min(per_chunk_max, int(input_tokens * 0.9)))
            chunk_min = min(per_chunk_min, int(chunk_max * 0.75))
            try:
                generated = self._generate(
                    tokenizer, model, spec['prefix'] + chunk,
                    spec['input_tokens'], chunk_max, chunk_min, num_beams,
                )
            except Exception as e:  # keep going: one bad chunk should not lose the rest
                logger.warning(f"{method.upper()} failed on a chunk: {e}")
                continue
            vocabulary = _vocabulary(chunk)
            for sentence in _tidy(generated):
                key = re.sub(r'[^a-z0-9]+', '', sentence.lower())
                if key in seen:
                    continue
                if not _is_supported(sentence, vocabulary):
                    logger.info(f"Dropped unsupported generated sentence: {sentence[:80]}")
                    continue
                seen.add(key)
                result.append(sentence)
        return result, len(chunks)

    def _model_name(self, method: str) -> str:
        return self.bart_model_name if method == 'bart' else self.t5_model_name

    def summarize_with_bart(self, text: str, max_length: int = 300, min_length: int = 100, num_beams: int = 4) -> Dict[str, Any]:
        """Summarize raw text with BART (kept for callers that pass plain text)."""
        return self.summarize_sentences(self._split(text), 'bart', max_length, min_length, num_beams)

    def summarize_with_t5(self, text: str, max_length: int = 300, min_length: int = 100, num_beams: int = 4) -> Dict[str, Any]:
        """Summarize raw text with T5 (kept for callers that pass plain text)."""
        return self.summarize_sentences(self._split(text), 't5', max_length, min_length, num_beams)

    def clear_cache(self):
        """Unload models to free memory."""
        with _model_lock:
            _model_cache.clear()
        gc.collect()

    # ----------------------------------------------------------------- helpers

    @staticmethod
    def _generate(tokenizer, model, text, input_tokens, max_new, min_new, num_beams) -> str:
        import torch

        inputs = tokenizer(text, max_length=input_tokens, truncation=True, return_tensors='pt')
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
        with torch.no_grad():
            ids = model.generate(
                **inputs,
                max_length=max_new,
                min_length=min_new,
                num_beams=num_beams,
                no_repeat_ngram_size=3,
                length_penalty=2.0,
                early_stopping=True,
            )
        return tokenizer.decode(ids[0], skip_special_tokens=True)

    @staticmethod
    def _pack_chunks(sentences: List[str], tokenizer, budget: int) -> List[str]:
        """Group whole sentences into chunks of at most `budget` tokens."""
        chunks: List[str] = []
        current: List[str] = []
        used = 0
        for sentence in sentences:
            n = len(tokenizer.encode(sentence, add_special_tokens=False))
            if current and used + n > budget:
                chunks.append(' '.join(current))
                current, used = [], 0
            current.append(sentence)
            used += n
        if current:
            chunks.append(' '.join(current))
        return chunks

    @staticmethod
    def _split(text: str) -> List[str]:
        return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text or '') if len(s.strip()) > 20]

    @staticmethod
    def _fallback(sentences: List[str], method: str) -> Dict[str, Any]:
        chosen = sentences[:5]
        return {
            'summary': ' '.join(chosen),
            'sentences': chosen,
            'method': f'{method}_fallback_extractive',
            'model': 'none',
            'note': f'{method.upper()} model not available; showing the first sentences instead.',
            'num_sentences': len(chosen),
        }
