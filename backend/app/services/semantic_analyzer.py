"""
Semantic similarity analysis using Sentence-BERT embeddings.
Computes document embeddings, pairwise cosine similarities,
and performs K-means clustering of research papers.
"""
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)

try:
    from sklearn.cluster import KMeans
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("scikit-learn not available. Similarity matrix and clustering are disabled.")

_embedding_model_cache = None

SENTENCE_TRANSFORMERS_AVAILABLE = None

def _get_embedding_model(model_name: str = "all-MiniLM-L6-v2"):
    """Lazily load and cache the sentence transformer model."""
    global _embedding_model_cache, SENTENCE_TRANSFORMERS_AVAILABLE
    if _embedding_model_cache is None:
        try:
            from sentence_transformers import SentenceTransformer
            SENTENCE_TRANSFORMERS_AVAILABLE = True
            logger.info(f"Loading sentence transformer: {model_name}")
            _embedding_model_cache = SentenceTransformer(model_name)
            logger.info("Sentence transformer loaded")
        except Exception as e:
            SENTENCE_TRANSFORMERS_AVAILABLE = False
            logger.warning(f"SentenceTransformer not available ({e}). Semantic analysis will use TF-IDF fallback.")
            return None
    return _embedding_model_cache


class SemanticAnalyzer:
    """
    Semantic analysis using Sentence-BERT (all-MiniLM-L6-v2).
    
    Computes:
    - Sentence and document embeddings
    - Cosine similarity matrix between papers
    - K-means clustering
    - Topic similarity
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.embeddings_cache: Dict[str, np.ndarray] = {}
    
    def get_text_embedding(self, text: str) -> Optional[np.ndarray]:
        """
        Generate semantic embedding for a text string.
        Uses Sentence-BERT for dense vector representation.
        Falls back to TF-IDF sparse vector if model unavailable.
        """
        model = _get_embedding_model(self.model_name)
        
        if model is not None:
            try:
                # Truncate to avoid memory issues
                text_truncated = text[:5000]
                embedding = model.encode(text_truncated, convert_to_numpy=True)
                return embedding
            except Exception as e:
                logger.error(f"Embedding generation failed: {e}")
        
        # TF-IDF fallback
        return self._tfidf_embedding(text)
    
    def _tfidf_embedding(self, text: str) -> Optional[np.ndarray]:
        """TF-IDF based embedding as fallback."""
        if not SKLEARN_AVAILABLE:
            return None
        from sklearn.feature_extraction.text import TfidfVectorizer
        try:
            vectorizer = TfidfVectorizer(max_features=512, stop_words='english')
            matrix = vectorizer.fit_transform([text])
            return matrix.toarray()[0]
        except Exception:
            return None
    
    def compute_document_embeddings(
        self,
        papers: List[Dict[str, Any]]
    ) -> Dict[str, np.ndarray]:
        """
        Compute embeddings for a list of papers.
        
        Args:
            papers: List of dicts with 'id' and 'text' keys
            
        Returns:
            Dict mapping paper_id to its embedding vector
        """
        embeddings = {}
        for paper in papers:
            paper_id = paper['id']
            text = paper.get('text', paper.get('full_text', ''))
            
            if paper_id in self.embeddings_cache:
                embeddings[paper_id] = self.embeddings_cache[paper_id]
                continue
            
            embedding = self.get_text_embedding(text[:5000])
            if embedding is not None:
                embeddings[paper_id] = embedding
                self.embeddings_cache[paper_id] = embedding
        
        return embeddings
    
    def compute_similarity_matrix(
        self,
        paper_ids: List[str],
        embeddings: Dict[str, np.ndarray]
    ) -> np.ndarray:
        """
        Compute pairwise cosine similarity matrix.
        
        Args:
            paper_ids: Ordered list of paper IDs
            embeddings: Dict of paper_id -> embedding
            
        Returns:
            NxN numpy array of cosine similarities (0.0 to 1.0)
        """
        n = len(paper_ids)
        matrix = np.zeros((n, n))
        
        valid_embeddings = []
        valid_indices = []
        
        for i, pid in enumerate(paper_ids):
            if pid in embeddings:
                valid_embeddings.append(embeddings[pid])
                valid_indices.append(i)
        
        if not valid_embeddings or not SKLEARN_AVAILABLE:
            return matrix
        
        try:
            embedding_matrix = np.vstack(valid_embeddings)
            sim_matrix = cosine_similarity(embedding_matrix)
            
            for i, vi in enumerate(valid_indices):
                for j, vj in enumerate(valid_indices):
                    matrix[vi][vj] = float(sim_matrix[i][j])
        
        except Exception as e:
            logger.error(f"Similarity matrix computation failed: {e}")
        
        return matrix
    
    def cluster_papers(
        self,
        paper_ids: List[str],
        embeddings: Dict[str, np.ndarray],
        n_clusters: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Cluster papers using K-means on their embeddings.
        
        Args:
            paper_ids: List of paper IDs
            embeddings: Dict of paper_id -> embedding
            n_clusters: Number of clusters (auto-determined if None)
            
        Returns:
            Dict with cluster assignments and centroids
        """
        if not SKLEARN_AVAILABLE:
            return {'clusters': {i: [pid] for i, pid in enumerate(paper_ids)}}
        
        valid_ids = [pid for pid in paper_ids if pid in embeddings]
        if len(valid_ids) < 2:
            return {'clusters': {0: valid_ids}}
        
        # Auto-determine clusters
        if n_clusters is None:
            n_clusters = max(2, len(valid_ids) // 3)
            n_clusters = min(n_clusters, len(valid_ids))
        
        try:
            embedding_matrix = np.vstack([embeddings[pid] for pid in valid_ids])
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            labels = kmeans.fit_predict(embedding_matrix)
            
            clusters = {}
            for pid, label in zip(valid_ids, labels):
                cluster_id = int(label)
                if cluster_id not in clusters:
                    clusters[cluster_id] = []
                clusters[cluster_id].append(pid)
            
            return {
                'clusters': clusters,
                'n_clusters': n_clusters,
                'inertia': float(kmeans.inertia_),
            }
        
        except Exception as e:
            logger.error(f"Clustering failed: {e}")
            return {'clusters': {0: valid_ids}}
    
    def compute_section_similarity(
        self,
        paper1_sections: Dict[str, str],
        paper2_sections: Dict[str, str]
    ) -> Dict[str, float]:
        """
        Compute semantic similarity between corresponding sections of two papers.
        
        Returns:
            Dict mapping section name to similarity score (0.0-1.0)
        """
        section_names = ['abstract', 'methodology', 'results', 'conclusion']
        similarities = {}
        
        for section in section_names:
            text1 = paper1_sections.get(section, '')
            text2 = paper2_sections.get(section, '')
            
            if not text1 or not text2:
                similarities[section] = None
                continue
            
            emb1 = self.get_text_embedding(text1[:2000])
            emb2 = self.get_text_embedding(text2[:2000])
            
            if emb1 is not None and emb2 is not None and SKLEARN_AVAILABLE:
                try:
                    sim = cosine_similarity(
                        emb1.reshape(1, -1),
                        emb2.reshape(1, -1)
                    )[0][0]
                    similarities[section] = float(sim)
                except Exception:
                    similarities[section] = None
            else:
                similarities[section] = None
        
        return similarities
