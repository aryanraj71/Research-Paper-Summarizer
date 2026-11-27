"""
Multi-paper comparison module.
Extracts and compares: research problem, methodology, datasets,
algorithms, metrics, findings, limitations, and future scope.
"""
import re
import logging
from typing import List, Dict, Any, Optional
import json

logger = logging.getLogger(__name__)


class PaperComparator:
    """
    Compares multiple research papers across key dimensions.
    Uses pattern matching + semantic analysis to extract structured information.
    """
    
    # Patterns for extracting key information
    DATASET_PATTERNS = [
        r'\b(?:dataset|corpus|benchmark|data\s+set)\s*(?:called|named|:)?\s*([A-Z][A-Za-z0-9\-_]+)',
        r'\b(?:used?|evaluated?\s+on|tested?\s+on)\s+(?:the\s+)?([A-Z][A-Za-z0-9\-_]+)\s+dataset',
        r'\b([A-Z][A-Z0-9\-]+)\s+(?:dataset|corpus|benchmark)',
    ]
    
    METRIC_PATTERNS = [
        r'\b(accuracy|precision|recall|F1|F-1|BLEU|ROUGE|AUC|mAP|NDCG|perplexity|RMSE|MAE)\b',
    ]
    
    ALGORITHM_PATTERNS = [
        r'\b(BERT|GPT|T5|BART|RoBERTa|XLNet|DeBERTa|LSTM|CNN|ResNet|VGG|Transformer|'
        r'SVM|Random Forest|XGBoost|LightGBM|BiLSTM|GAN|VAE|CLIP|ViT)\b',
    ]
    
    def compare_papers(
        self,
        papers: List[Dict[str, Any]],
        similarity_matrix: Optional[List[List[float]]] = None
    ) -> Dict[str, Any]:
        """
        Generate a structured comparison of multiple research papers.
        
        Args:
            papers: List of paper dicts with keys: id, title, full_text, sections, metadata
            similarity_matrix: Optional precomputed similarity scores
            
        Returns:
            Structured comparison data
        """
        if len(papers) < 2:
            return {'error': 'At least 2 papers required for comparison'}
        
        comparison = {
            'papers': [],
            'comparison_table': [],
            'methodology_comparison': [],
            'dataset_comparison': [],
            'algorithm_comparison': [],
            'metric_comparison': [],
            'findings_comparison': [],
            'similarity_summary': {},
        }
        
        # Extract information from each paper
        paper_info_list = []
        for paper in papers:
            info = self._extract_paper_info(paper)
            paper_info_list.append(info)
            comparison['papers'].append({
                'id': paper['id'],
                'title': paper.get('title') or paper.get('metadata', {}).get('title') or 'Title not found in paper',
                'year': paper.get('year') or paper.get('metadata', {}).get('year') or 'Not found in paper',
                'authors': paper.get('authors') or paper.get('metadata', {}).get('authors') or 'Not found in paper',
            })
        
        # Build comparison table
        comparison_dimensions = [
            'research_problem', 'objectives', 'methodology',
            'datasets', 'algorithms', 'metrics',
            'main_findings', 'limitations', 'future_scope'
        ]
        
        for dim in comparison_dimensions:
            row = {
                'dimension': dim.replace('_', ' ').title(),
                'values': []
            }
            for info in paper_info_list:
                row['values'].append({
                    'paper_id': info['paper_id'],
                    'paper_title': info['title'],
                    'value': info.get(dim, 'Not found in paper'),
                    'confidence': info.get(f'{dim}_confidence', 'inferred'),
                })
            comparison['comparison_table'].append(row)
        
        # Methodology comparison
        for info in paper_info_list:
            comparison['methodology_comparison'].append({
                'paper_id': info['paper_id'],
                'title': info['title'],
                'methodology': info.get('methodology', 'Not found in paper'),
                'algorithms': info.get('algorithms', []),
                'approach_type': info.get('approach_type', 'Not determined'),
            })
        
        # Dataset comparison
        for info in paper_info_list:
            comparison['dataset_comparison'].append({
                'paper_id': info['paper_id'],
                'title': info['title'],
                'datasets': info.get('datasets', []),
                'dataset_description': info.get('dataset_description', 'Not found in paper'),
            })
        
        # Algorithm comparison
        for info in paper_info_list:
            comparison['algorithm_comparison'].append({
                'paper_id': info['paper_id'],
                'title': info['title'],
                'algorithms': info.get('algorithms', []),
                'metrics': info.get('metrics', []),
            })
        
        # Similarity summary
        if similarity_matrix:
            comparison['similarity_summary'] = {
                'matrix': similarity_matrix,
                'paper_ids': [p['id'] for p in papers],
            }
        
        return comparison
    
    def _extract_paper_info(self, paper: Dict[str, Any]) -> Dict[str, Any]:
        """Extract structured information from a single paper."""
        full_text = paper.get('full_text', '')
        sections = paper.get('sections', {})
        metadata = paper.get('metadata', {})
        
        info = {
            'paper_id': paper['id'],
            'title': metadata.get('title') or paper.get('title') or 'Not found in paper',
        }
        
        # Research problem (from abstract or introduction)
        problem_text = sections.get('abstract', '') or sections.get('introduction', '') or full_text[:1000]
        info['research_problem'] = self._extract_research_problem(problem_text)
        
        # Objectives
        intro_text = sections.get('introduction', '') or full_text[:2000]
        info['objectives'] = self._extract_objectives(intro_text)
        
        # Methodology
        method_text = sections.get('methodology', '') or sections.get('experiments', '') or ''
        info['methodology'] = self._extract_methodology(method_text) if method_text else 'Not found in paper'
        
        # Datasets
        info['datasets'] = self._extract_datasets(full_text)
        info['dataset_description'] = ', '.join(info['datasets']) if info['datasets'] else 'Not found in paper'
        
        # Algorithms
        info['algorithms'] = self._extract_algorithms(full_text)
        
        # Metrics
        info['metrics'] = self._extract_metrics(full_text)
        
        # Main findings
        result_text = sections.get('results', '') or sections.get('conclusion', '') or ''
        info['main_findings'] = self._extract_findings(result_text) if result_text else 'Not found in paper'
        
        # Limitations and future scope
        conclusion_text = sections.get('conclusion', '') or full_text[-2000:]
        info['limitations'] = self._extract_limitations(conclusion_text)
        info['future_scope'] = self._extract_future_scope(conclusion_text)
        
        return info
    
    def _extract_research_problem(self, text: str) -> str:
        """Extract the core research problem statement."""
        if not text:
            return 'Not found in paper'
        
        patterns = [
            r'(?i)(?:this paper|we|our work)\s+(?:address|tackle|solve|propose|present|investigate)\s+([^.]+\.)',
            r'(?i)(?:the problem of|the challenge of|the issue of)\s+([^.]+\.)',
            r'(?i)(?:in this (?:paper|work|study)),?\s+([^.]+\.)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text[:2000])
            if match:
                return match.group(1).strip()[:300]
        
        # Fallback: return first meaningful sentence
        sentences = re.split(r'(?<=[.!?])\s+', text)
        for s in sentences[:3]:
            if len(s) > 50:
                return s[:300]
        
        return 'Not found in paper'
    
    def _extract_objectives(self, text: str) -> str:
        """Extract research objectives."""
        patterns = [
            r'(?i)(?:our (?:goal|aim|objective|purpose) is to)\s+([^.]+\.)',
            r'(?i)(?:we aim to|we propose to|we seek to)\s+([^.]+\.)',
            r'(?i)(?:the (?:goal|aim|objective) of this (?:paper|work|study) is)\s+([^.]+\.)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()[:300]
        return 'Not found in paper'
    
    def _extract_methodology(self, text: str) -> str:
        """Extract methodology description."""
        if not text:
            return 'Not found in paper'
        paragraphs = text.split('\n\n')
        for p in paragraphs[:3]:
            p = p.strip()
            if len(p) > 100:
                return p[:400]
        return text[:400] if text else 'Not found in paper'
    
    def _extract_datasets(self, text: str) -> List[str]:
        """Extract dataset names using regex patterns."""
        datasets = set()
        for pattern in self.DATASET_PATTERNS:
            matches = re.findall(pattern, text)
            datasets.update(matches)
        
        # Filter out common false positives
        false_positives = {'The', 'A', 'An', 'Our', 'This', 'We', 'It'}
        datasets = [d for d in datasets if d not in false_positives and len(d) > 1]
        
        return list(datasets)[:10]
    
    def _extract_algorithms(self, text: str) -> List[str]:
        """Extract algorithm/model names."""
        algorithms = set()
        for pattern in self.ALGORITHM_PATTERNS:
            matches = re.findall(pattern, text)
            algorithms.update(matches)
        return list(algorithms)[:10]
    
    def _extract_metrics(self, text: str) -> List[str]:
        """Extract evaluation metrics."""
        metrics = set()
        for pattern in self.METRIC_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            metrics.update([m.upper() for m in matches])
        return list(metrics)
    
    def _extract_findings(self, text: str) -> str:
        """Extract main findings from results/conclusion."""
        if not text:
            return 'Not found in paper'
        
        patterns = [
            r'(?i)(?:results? show|experiments? show|we show|we demonstrate|we find)\s+(?:that\s+)?([^.]+\.)',
            r'(?i)(?:our (?:approach|method|model) (?:achieves|outperforms|obtains))\s+([^.]+\.)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()[:400]
        
        # Return first sentences of conclusion
        sentences = re.split(r'(?<=[.!?])\s+', text)
        result_sentences = [s for s in sentences[:5] if len(s) > 40]
        return ' '.join(result_sentences[:3])[:400] if result_sentences else 'Not found in paper'
    
    def _extract_limitations(self, text: str) -> str:
        """Extract mentioned limitations."""
        patterns = [
            r'(?i)(?:limitation|drawback|weakness|shortcoming)s?\s+(?:of\s+(?:our|this)\s+(?:approach|method|work)\s+)?(?:include|are|is)\s+([^.]+\.)',
            r'(?i)(?:one limitation|a limitation|the limitation)\s+(?:of\s+(?:our|this)\s+work\s+)?is\s+([^.]+\.)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()[:300]
        
        for sent in re.split(r'(?<=[.!?])\s+', text):
            if re.search(r'(?i)limitation|drawback|not (?:consider|address|handle)', sent):
                return sent.strip()[:300]
        
        return 'Not found in paper'
    
    def _extract_future_scope(self, text: str) -> str:
        """Extract future research directions."""
        patterns = [
            r'(?i)(?:future (?:work|research|directions?|studies))\s+(?:include|will|may|could|should|might)\s+([^.]+\.)',
            r'(?i)(?:in (?:the )?future,?)\s+([^.]+\.)',
            r'(?i)(?:we plan to|we intend to|we will)\s+([^.]+\.)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()[:300]
        return 'Not found in paper'
