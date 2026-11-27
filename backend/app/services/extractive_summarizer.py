"""
Extractive summarization using TF-IDF scoring and TextRank algorithm.
Implements genuine NLP algorithms without LLM assistance.
"""
import numpy as np
import re
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

try:
    import networkx as nx
    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False

try:
    import nltk
    from nltk.tokenize import sent_tokenize
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False


class ExtractiveSummarizer:
    """
    Implements TF-IDF and TextRank extractive summarization algorithms.
    
    TF-IDF: Scores sentences based on term frequency-inverse document frequency.
    TextRank: Graph-based algorithm similar to PageRank for sentence ranking.
    """
    
    def __init__(self):
        self.min_sentence_length = 20
        self.max_sentence_length = 500
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        if NLTK_AVAILABLE:
            try:
                sentences = sent_tokenize(text)
            except Exception:
                sentences = re.split(r'(?<=[.!?])\s+', text)
        else:
            sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Filter sentences by length
        filtered = []
        for s in sentences:
            s = s.strip()
            if self.min_sentence_length <= len(s) <= self.max_sentence_length:
                filtered.append(s)
        
        return filtered
    
    def tfidf_summarize(
        self,
        text: str,
        num_sentences: int = 5,
        return_scores: bool = False
    ) -> Dict[str, Any]:
        """
        TF-IDF based extractive summarization.
        
        Algorithm:
        1. Split text into sentences
        2. Build TF-IDF matrix (each sentence as a document)
        3. Score each sentence as sum of its TF-IDF values
        4. Select top-k sentences preserving original order
        
        Args:
            text: Input text to summarize
            num_sentences: Number of sentences to include in summary
            return_scores: Whether to return individual sentence scores
            
        Returns:
            Dict with keys: summary, method, sentence_scores (optional)
        """
        if not SKLEARN_AVAILABLE:
            return self._fallback_summary(text, num_sentences, "tfidf")
        
        sentences = self._split_sentences(text)
        
        if len(sentences) <= num_sentences:
            return {
                'summary': ' '.join(sentences),
                'method': 'tfidf',
                'num_sentences': len(sentences),
                'sentence_scores': {},
            }
        
        try:
            # Build TF-IDF matrix
            vectorizer = TfidfVectorizer(
                stop_words='english',
                max_features=10000,
                ngram_range=(1, 2),
                min_df=1,
            )
            tfidf_matrix = vectorizer.fit_transform(sentences)
            
            # Score sentences: sum of TF-IDF values
            sentence_scores = np.array(tfidf_matrix.sum(axis=1)).flatten()
            
            # Normalize scores
            if sentence_scores.max() > 0:
                sentence_scores = sentence_scores / sentence_scores.max()
            
            # Get top-k sentence indices
            top_indices = np.argsort(sentence_scores)[-num_sentences:]
            top_indices = sorted(top_indices)  # Preserve original order
            
            selected_sentences = [sentences[i] for i in top_indices]
            summary = ' '.join(selected_sentences)
            
            result = {
                'summary': summary,
                'method': 'tfidf',
                'num_sentences': len(selected_sentences),
                'total_sentences': len(sentences),
            }
            
            if return_scores:
                result['sentence_scores'] = {
                    sentences[i]: float(sentence_scores[i])
                    for i in range(len(sentences))
                }
            
            return result
            
        except Exception as e:
            logger.error(f"TF-IDF summarization failed: {e}")
            return self._fallback_summary(text, num_sentences, "tfidf")
    
    def textrank_summarize(
        self,
        text: str,
        num_sentences: int = 5,
        similarity_threshold: float = 0.1,
        damping_factor: float = 0.85,
        return_scores: bool = False
    ) -> Dict[str, Any]:
        """
        TextRank extractive summarization using sentence similarity graph.
        
        Algorithm:
        1. Split text into sentences
        2. Compute TF-IDF vectors for each sentence
        3. Build a fully-connected graph where edge weights = cosine similarity
        4. Apply PageRank to find most important sentences
        5. Select top-k sentences preserving original order
        
        Args:
            text: Input text to summarize
            num_sentences: Number of sentences to select
            similarity_threshold: Minimum similarity for graph edges
            damping_factor: PageRank damping factor (usually 0.85)
            return_scores: Whether to return sentence scores
            
        Returns:
            Dict with summary and metadata
        """
        if not SKLEARN_AVAILABLE or not NETWORKX_AVAILABLE:
            return self._fallback_summary(text, num_sentences, "textrank")
        
        sentences = self._split_sentences(text)
        
        if len(sentences) <= num_sentences:
            return {
                'summary': ' '.join(sentences),
                'method': 'textrank',
                'num_sentences': len(sentences),
            }
        
        try:
            # Build TF-IDF vectors for each sentence
            vectorizer = TfidfVectorizer(stop_words='english', min_df=1)
            tfidf_matrix = vectorizer.fit_transform(sentences)
            
            # Compute pairwise cosine similarity matrix
            similarity_matrix = cosine_similarity(tfidf_matrix, tfidf_matrix)
            
            # Apply threshold: remove weak similarities
            similarity_matrix[similarity_matrix < similarity_threshold] = 0
            np.fill_diagonal(similarity_matrix, 0)
            
            # Build graph with sentences as nodes
            graph = nx.from_numpy_array(similarity_matrix)
            
            # Apply PageRank
            scores = nx.pagerank(
                graph,
                alpha=damping_factor,
                max_iter=200,
                tol=1.0e-6
            )
            
            # Sort by score, then select top-k preserving order
            ranked_sentences = sorted(
                scores.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            top_indices = sorted([idx for idx, _ in ranked_sentences[:num_sentences]])
            selected_sentences = [sentences[i] for i in top_indices]
            summary = ' '.join(selected_sentences)
            
            result = {
                'summary': summary,
                'method': 'textrank',
                'num_sentences': len(selected_sentences),
                'total_sentences': len(sentences),
            }
            
            if return_scores:
                result['sentence_scores'] = {
                    sentences[i]: scores[i]
                    for i in range(len(sentences))
                }
            
            return result
            
        except Exception as e:
            logger.error(f"TextRank summarization failed: {e}")
            return self._fallback_summary(text, num_sentences, "textrank")
    
    def summarize_sentences(
        self,
        sentences: List[str],
        method: str = 'textrank',
        num_sentences: Optional[int] = 5,
        redundancy_threshold: float = 0.5,
        word_budget: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Pick the most important of an already-cleaned list of sentences.

        The length is set either by `num_sentences` (a fixed count) or by
        `word_budget` (keep adding the next-best sentence until the summary
        reaches about that many words). When both are given, `word_budget` wins.

        Unlike summarize_long_document, the input is not re-split, so sentences
        containing abbreviations such as "et al." or "Fig." stay intact. The
        whole document is ranked in one pass, a candidate that repeats an
        already selected sentence is skipped, and the chosen sentences are
        returned in their original order so the summary reads naturally.
        """
        sentences = [s for s in sentences if s and s.strip()]
        if not sentences:
            return {'summary': '', 'sentences': [], 'method': method, 'num_sentences': 0}
        if word_budget:
            num_sentences = None
        elif not num_sentences:
            num_sentences = 5

        def long_enough(chosen_idx: List[int]) -> bool:
            if word_budget:
                return sum(len(sentences[i].split()) for i in chosen_idx) >= word_budget
            return len(chosen_idx) >= num_sentences

        if not SKLEARN_AVAILABLE or (method == 'textrank' and not NETWORKX_AVAILABLE):
            picked: List[int] = []
            for i in range(len(sentences)):
                if long_enough(picked):
                    break
                picked.append(i)
            chosen = [sentences[i] for i in picked]
            return {'summary': ' '.join(chosen), 'sentences': chosen,
                    'method': f'{method}_fallback', 'num_sentences': len(chosen)}

        vectorizer = TfidfVectorizer(stop_words='english', sublinear_tf=True)
        matrix = vectorizer.fit_transform(sentences)
        similarity = cosine_similarity(matrix)

        if method == 'tfidf':
            # Centroid method: score each sentence by the cosine similarity of
            # its TF-IDF vector to the mean vector of the whole document, i.e.
            # how well it covers the paper's most characteristic terms. Cosine
            # normalises for length, so neither long run-on sentences nor
            # short trivial ones are favoured.
            centroid = np.asarray(matrix.mean(axis=0))
            scores = cosine_similarity(matrix, centroid).ravel()
        else:
            graph_weights = similarity.copy()
            graph_weights[graph_weights < 0.1] = 0
            np.fill_diagonal(graph_weights, 0)
            ranks = nx.pagerank(nx.from_numpy_array(graph_weights), alpha=0.85, max_iter=200, tol=1.0e-6)
            scores = np.array([ranks[i] for i in range(len(sentences))])

        selected: List[int] = []
        for idx in np.argsort(-scores):
            if long_enough(selected):
                break
            if all(similarity[idx][j] < redundancy_threshold for j in selected):
                selected.append(int(idx))
        selected.sort()
        chosen = [sentences[i] for i in selected]
        return {
            'summary': ' '.join(chosen),
            'sentences': chosen,
            'method': method,
            'num_sentences': len(chosen),
            'total_sentences': len(sentences),
        }

    # Share of each section's sentences kept, and the min / max per section.
    DETAIL_LEVELS = {
        'brief': (0.12, 2, 5),
        'standard': (0.25, 3, 10),
        'detailed': (0.4, 4, 16),
    }

    def summarize_sections(
        self,
        sections: List[Any],
        method: str = 'textrank',
        detail: str = 'standard',
        redundancy_threshold: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """
        Summarize each section separately, keeping a share of its sentences
        proportional to its length, so long sections get more space than short
        ones and every part of the paper is represented. Within a section the
        picks are spread over its subsections.

        `sections` are objects with .title, .sentences and .groups (subsection
        index per sentence). Term weights (IDF) come from the whole paper;
        sentences are ranked against their own section (TF-IDF: section
        centroid, TextRank: PageRank over the section's sentence graph).
        """
        ratio, min_n, max_n = self.DETAIL_LEVELS.get(detail, self.DETAIL_LEVELS['standard'])
        all_sentences = [s for sec in sections for s in sec.sentences]
        if not all_sentences:
            return []
        if not SKLEARN_AVAILABLE or (method == 'textrank' and not NETWORKX_AVAILABLE):
            return [{'title': sec.title, 'sentences': sec.sentences[:min_n]} for sec in sections]

        matrix = TfidfVectorizer(stop_words='english', sublinear_tf=True).fit_transform(all_sentences)
        results = []
        offset = 0
        for sec in sections:
            sents = sec.sentences
            rows = matrix[offset:offset + len(sents)]
            offset += len(sents)
            if len(sents) <= min_n:
                results.append({'title': sec.title, 'sentences': list(sents)})
                continue

            target = max(min_n, min(max_n, round(len(sents) * ratio)))
            similarity = cosine_similarity(rows)
            if method == 'tfidf':
                centroid = np.asarray(rows.mean(axis=0))
                scores = cosine_similarity(rows, centroid).ravel()
            else:
                weights = similarity.copy()
                weights[weights < 0.1] = 0
                np.fill_diagonal(weights, 0)
                ranks = nx.pagerank(nx.from_numpy_array(weights), alpha=0.85, max_iter=200, tol=1.0e-6)
                scores = np.array([ranks[i] for i in range(len(sents))])

            quotas = self._group_quotas(sec.groups, target)
            chosen: List[int] = []
            taken = {g: 0 for g in quotas}
            for idx in np.argsort(-scores):
                group = sec.groups[idx]
                if taken[group] >= quotas[group]:
                    continue
                if all(similarity[idx][j] < redundancy_threshold for j in chosen):
                    chosen.append(int(idx))
                    taken[group] += 1
                if len(chosen) >= target:
                    break
            chosen.sort()
            results.append({'title': sec.title, 'sentences': [sents[i] for i in chosen]})
        return results

    @staticmethod
    def _group_quotas(groups: List[int], target: int) -> Dict[int, int]:
        """Split `target` picks over subsections in proportion to their size."""
        sizes: Dict[int, int] = {}
        for g in groups:
            sizes[g] = sizes.get(g, 0) + 1
        total = len(groups)
        quotas = {g: max(1, round(target * n / total)) for g, n in sizes.items()}
        # Trim (largest groups first) or top up so the quotas add up to target.
        while sum(quotas.values()) > target and any(q > 1 for q in quotas.values()):
            g = max(quotas, key=lambda k: quotas[k])
            quotas[g] -= 1
        while sum(quotas.values()) < target and any(quotas[g] < sizes[g] for g in quotas):
            g = max((k for k in quotas if quotas[k] < sizes[k]), key=lambda k: sizes[k] - quotas[k])
            quotas[g] += 1
        return quotas

    def _fallback_summary(self, text: str, num_sentences: int, method: str) -> Dict[str, Any]:
        """Fallback: return first N sentences."""
        sentences = self._split_sentences(text)
        selected = sentences[:num_sentences]
        return {
            'summary': ' '.join(selected),
            'method': f'{method}_fallback',
            'num_sentences': len(selected),
        }
    
    def summarize_long_document(
        self,
        text: str,
        method: str = 'textrank',
        num_sentences: int = 10,
        chunk_size: int = 50
    ) -> Dict[str, Any]:
        """
        Handle long documents by chunking and hierarchical summarization.
        
        Args:
            text: Long document text
            method: 'tfidf' or 'textrank'
            num_sentences: Total sentences in final summary
            chunk_size: Sentences per chunk
        """
        sentences = self._split_sentences(text)
        
        if len(sentences) <= chunk_size:
            if method == 'tfidf':
                return self.tfidf_summarize(text, num_sentences)
            else:
                return self.textrank_summarize(text, num_sentences)
        
        # Chunk the sentences
        chunks = []
        for i in range(0, len(sentences), chunk_size):
            chunk = ' '.join(sentences[i:i + chunk_size])
            chunks.append(chunk)
        
        # Summarize each chunk (fewer sentences per chunk)
        sentences_per_chunk = max(2, num_sentences // len(chunks))
        chunk_summaries = []
        
        for chunk in chunks:
            if method == 'tfidf':
                result = self.tfidf_summarize(chunk, sentences_per_chunk)
            else:
                result = self.textrank_summarize(chunk, sentences_per_chunk)
            chunk_summaries.append(result['summary'])
        
        # Final pass on combined chunk summaries
        combined = ' '.join(chunk_summaries)
        
        if method == 'tfidf':
            final = self.tfidf_summarize(combined, num_sentences)
        else:
            final = self.textrank_summarize(combined, num_sentences)
        
        final['method'] = f'{method}_hierarchical'
        final['chunks_processed'] = len(chunks)
        return final
