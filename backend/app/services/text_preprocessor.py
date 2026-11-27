"""
NLP text preprocessing pipeline.
Handles cleaning, tokenization, lemmatization, stopword removal,
and sentence segmentation while preserving academic terminology.
"""
import re
import string
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

# Try to import NLP libraries; fall back gracefully
try:
    import nltk
    from nltk.tokenize import sent_tokenize, word_tokenize
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logger.warning("NLTK not available. Using basic text processing.")

try:
    import spacy
    try:
        nlp_model = spacy.load("en_core_web_sm")
        SPACY_AVAILABLE = True
    except OSError:
        SPACY_AVAILABLE = False
        logger.warning("spaCy model 'en_core_web_sm' not found. Run: python -m spacy download en_core_web_sm")
except ImportError:
    SPACY_AVAILABLE = False
    logger.warning("spaCy not available.")


class TextPreprocessor:
    """Comprehensive NLP text preprocessing for research papers."""
    
    def __init__(self):
        self.lemmatizer = WordNetLemmatizer() if NLTK_AVAILABLE else None
        self.stop_words = set(stopwords.words('english')) if NLTK_AVAILABLE else set()
        # Terms to preserve (remove from stopwords)
        self.preserve_terms = {
            'not', 'no', 'nor', 'neither', 'never', 'without',
            'however', 'although', 'whereas', 'despite', 'versus',
            'against', 'before', 'after', 'above', 'below',
        }
        # Remove important negations from stopwords
        self.stop_words -= self.preserve_terms
    
    def preprocess(self, text: str, preserve_sentences: bool = True) -> Dict[str, Any]:
        """
        Full preprocessing pipeline for research paper text.
        
        Args:
            text: Raw text to preprocess
            preserve_sentences: If True, maintain sentence boundaries
            
        Returns:
            Dict with keys: cleaned_text, tokens, sentences, preprocessed_text
        """
        if not text or not text.strip():
            return {
                'cleaned_text': '',
                'tokens': [],
                'sentences': [],
                'preprocessed_text': '',
                'word_count': 0,
            }
        
        # Step 1: Clean text
        cleaned = self.clean_text(text)
        
        # Step 2: Sentence segmentation
        sentences = self.segment_sentences(cleaned)
        
        # Step 3: Tokenize and preprocess
        preprocessed_tokens = []
        for sentence in sentences:
            tokens = self.tokenize(sentence)
            tokens = self.remove_stopwords(tokens)
            tokens = self.lemmatize_tokens(tokens)
            preprocessed_tokens.extend(tokens)
        
        preprocessed_text = ' '.join(preprocessed_tokens)
        all_tokens = self.tokenize(cleaned)
        
        return {
            'cleaned_text': cleaned,
            'tokens': all_tokens,
            'sentences': sentences,
            'preprocessed_text': preprocessed_text,
            'word_count': len(all_tokens),
        }
    
    def clean_text(self, text: str) -> str:
        """Clean raw text while preserving academic content."""
        # Normalize unicode
        text = text.encode('ascii', 'ignore').decode('ascii')
        
        # Remove URLs
        text = re.sub(r'http[s]?://\S+', ' ', text)
        
        # Remove email addresses
        text = re.sub(r'\S+@\S+', ' ', text)
        
        # Remove page numbers (standalone numbers on lines)
        text = re.sub(r'^\s*\d+\s*$', '', text, flags=re.MULTILINE)
        
        # Remove excessive special characters but keep periods, commas, etc.
        text = re.sub(r'[^\w\s\.\,\;\:\!\?\-\(\)\[\]\'\"\/\%\+\=]', ' ', text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def segment_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        if NLTK_AVAILABLE:
            try:
                sentences = sent_tokenize(text)
                return [s.strip() for s in sentences if len(s.strip()) > 10]
            except Exception:
                pass
        
        # Fallback: simple regex-based sentence splitting
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if len(s.strip()) > 10]
    
    def tokenize(self, text: str) -> List[str]:
        """Tokenize text into words."""
        if NLTK_AVAILABLE:
            try:
                tokens = word_tokenize(text.lower())
                return [t for t in tokens if t.isalpha() and len(t) > 1]
            except Exception:
                pass
        
        # Fallback
        tokens = text.lower().split()
        return [t.strip(string.punctuation) for t in tokens
                if t.strip(string.punctuation).isalpha() and len(t) > 1]
    
    def remove_stopwords(self, tokens: List[str]) -> List[str]:
        """Remove stopwords while preserving important terms."""
        if not self.stop_words:
            return tokens
        return [t for t in tokens if t not in self.stop_words]
    
    def lemmatize_tokens(self, tokens: List[str]) -> List[str]:
        """Lemmatize tokens."""
        if self.lemmatizer:
            return [self.lemmatizer.lemmatize(t) for t in tokens]
        return tokens
    
    def preprocess_for_tfidf(self, text: str) -> str:
        """Preprocess text specifically for TF-IDF (returns string of cleaned tokens)."""
        result = self.preprocess(text)
        return result['preprocessed_text']
    
    def preprocess_for_summary(self, text: str) -> List[str]:
        """Return list of clean sentences for summarization."""
        result = self.preprocess(text, preserve_sentences=True)
        return result['sentences']
