"""
Research gap identification module.
Analyzes uploaded papers to identify potential research gaps,
underexplored areas, contradictions, and future directions.
"""
import re
import logging
from typing import List, Dict, Any, Optional
from collections import Counter

logger = logging.getLogger(__name__)

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


class ResearchGapAnalyzer:
    """
    Identifies research gaps within a set of uploaded papers.
    
    IMPORTANT: All gaps are relative to the uploaded papers only.
    Uses wording like "Potential research gap within the uploaded papers."
    Does not claim global unexplored areas from a small paper set.
    """
    
    def analyze_gaps(
        self,
        papers: List[Dict[str, Any]],
        comparison_data: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Identify research gaps from uploaded papers.
        
        Args:
            papers: List of paper dicts with text and metadata
            comparison_data: Optional precomputed comparison results
            
        Returns:
            List of identified research gaps with descriptions and evidence
        """
        gaps = []
        
        if len(papers) < 2:
            return [{
                'title': 'Insufficient Papers',
                'description': 'At least 2 papers are needed for gap analysis.',
                'gap_type': 'info',
                'supporting_papers': [],
            }]
        
        # 1. Common limitations analysis
        common_limitations = self._find_common_limitations(papers)
        gaps.extend(common_limitations)
        
        # 2. Methodology gaps
        method_gaps = self._find_methodology_gaps(papers)
        gaps.extend(method_gaps)
        
        # 3. Dataset coverage gaps
        dataset_gaps = self._find_dataset_gaps(papers)
        gaps.extend(dataset_gaps)
        
        # 4. Metric inconsistency / contradictory findings
        contradictions = self._find_contradictions(papers)
        gaps.extend(contradictions)
        
        # 5. Underexplored areas based on keyword frequency
        underexplored = self._find_underexplored_topics(papers)
        gaps.extend(underexplored)
        
        # Deduplicate and sort by importance
        seen_titles = set()
        unique_gaps = []
        for gap in gaps:
            if gap['title'] not in seen_titles:
                seen_titles.add(gap['title'])
                unique_gaps.append(gap)
        
        return unique_gaps[:15]  # Return top 15 gaps
    
    def _find_common_limitations(self, papers: List[Dict]) -> List[Dict]:
        """Identify limitations mentioned across multiple papers."""
        gaps = []
        
        limitation_keywords = [
            'computational cost', 'scalability', 'generalization',
            'domain-specific', 'labeled data', 'annotated data',
            'training time', 'inference time', 'memory', 'resource',
            'low-resource', 'multilingual', 'cross-domain', 'interpretability',
            'explainability', 'bias', 'fairness', 'robustness',
        ]
        
        paper_limitations = {}
        
        for paper in papers:
            full_text = paper.get('full_text', '').lower()
            sections = paper.get('sections', {})
            conclusion = sections.get('conclusion', full_text[-2000:]).lower()
            
            paper_id = paper['id']
            title = paper.get('metadata', {}).get('title') or paper.get('title') or 'Unknown Paper'
            
            found_limitations = []
            for kw in limitation_keywords:
                if kw in conclusion or kw in full_text[-3000:]:
                    found_limitations.append(kw)
            
            if found_limitations:
                paper_limitations[paper_id] = {
                    'title': title,
                    'limitations': found_limitations
                }
        
        # Find limitations shared by multiple papers
        all_found = []
        for pid, data in paper_limitations.items():
            all_found.extend(data['limitations'])
        
        counter = Counter(all_found)
        
        for limitation, count in counter.most_common():
            if count >= max(2, len(papers) // 2):
                supporting = [
                    data['title'] for data in paper_limitations.values()
                    if limitation in data['limitations']
                ]
                gaps.append({
                    'title': f'Common Limitation: {limitation.replace("-", " ").title()}',
                    'description': (
                        f"Potential research gap within the uploaded papers: "
                        f"Multiple papers ({count} out of {len(papers)}) acknowledge "
                        f"'{limitation}' as a limitation. This suggests an opportunity "
                        f"for research addressing this constraint."
                    ),
                    'gap_type': 'common_limitation',
                    'supporting_papers': supporting,
                    'frequency': count,
                })
        
        return gaps
    
    def _find_methodology_gaps(self, papers: List[Dict]) -> List[Dict]:
        """Find gaps in methodology coverage."""
        gaps = []
        
        methodology_areas = {
            'supervised_learning': ['supervised', 'labeled', 'classification', 'regression'],
            'unsupervised_learning': ['unsupervised', 'clustering', 'dimensionality reduction'],
            'transfer_learning': ['transfer learning', 'fine-tuning', 'pre-trained', 'pretrained'],
            'few_shot': ['few-shot', 'few shot', 'zero-shot', 'zero shot'],
            'reinforcement_learning': ['reinforcement learning', 'reward', 'policy'],
        }
        
        covered_areas = set()
        
        for paper in papers:
            full_text = paper.get('full_text', '').lower()
            for area, keywords in methodology_areas.items():
                if any(kw in full_text for kw in keywords):
                    covered_areas.add(area)
        
        uncovered = set(methodology_areas.keys()) - covered_areas
        
        if uncovered:
            readable_names = {
                'supervised_learning': 'Supervised Learning',
                'unsupervised_learning': 'Unsupervised Learning',
                'transfer_learning': 'Transfer Learning / Fine-tuning',
                'few_shot': 'Few-Shot / Zero-Shot Learning',
                'reinforcement_learning': 'Reinforcement Learning',
            }
            
            for area in list(uncovered)[:2]:
                gaps.append({
                    'title': f'Unexplored Approach: {readable_names.get(area, area)}',
                    'description': (
                        f"Potential research gap within the uploaded papers: "
                        f"None of the uploaded papers appear to explore "
                        f"{readable_names.get(area, area)} approaches. "
                        f"This may represent an opportunity for future research."
                    ),
                    'gap_type': 'methodology_gap',
                    'supporting_papers': [
                        paper.get('metadata', {}).get('title') or paper.get('title') or 'Unknown'
                        for paper in papers
                    ],
                    'frequency': 0,
                })
        
        return gaps
    
    def _find_dataset_gaps(self, papers: List[Dict]) -> List[Dict]:
        """Find gaps in dataset diversity."""
        gaps = []
        all_datasets = []
        
        for paper in papers:
            full_text = paper.get('full_text', '')
            dataset_matches = re.findall(
                r'\b([A-Z][A-Z0-9\-]+(?:\s+[0-9]+)?)\s+(?:dataset|corpus|benchmark)',
                full_text
            )
            all_datasets.extend(dataset_matches)
        
        unique_datasets = list(set(all_datasets))
        
        if len(unique_datasets) == 1:
            gaps.append({
                'title': 'Limited Dataset Diversity',
                'description': (
                    "Potential research gap within the uploaded papers: "
                    "Most uploaded papers appear to evaluate on the same dataset(s). "
                    "Cross-dataset evaluation and generalization studies may be underexplored."
                ),
                'gap_type': 'dataset_gap',
                'supporting_papers': [
                    paper.get('metadata', {}).get('title') or paper.get('title') or 'Unknown'
                    for paper in papers
                ],
                'frequency': len(papers),
            })
        
        return gaps
    
    def _find_contradictions(self, papers: List[Dict]) -> List[Dict]:
        """Identify potentially contradictory claims."""
        gaps = []
        
        positive_claims = []
        negative_claims = []
        
        positive_patterns = [
            r'(?i)(BERT|GPT|T5|BART|transformer)\s+(?:significantly\s+)?(?:outperforms|surpasses|exceeds)',
            r'(?i)(?:our|the)\s+(?:approach|method|model)\s+(?:achieves\s+)?(?:state-of-the-art|best)',
        ]
        negative_patterns = [
            r'(?i)(BERT|GPT|T5|BART|transformer)\s+(?:fails|struggles|underperforms)',
            r'(?i)(?:simple|traditional|baseline)\s+(?:methods?|approaches?)\s+(?:competitive|comparable|sufficient)',
        ]
        
        for paper in papers:
            full_text = paper.get('full_text', '')
            title = paper.get('metadata', {}).get('title') or paper.get('title') or 'Unknown'
            
            for p in positive_patterns:
                if re.search(p, full_text):
                    positive_claims.append(title)
                    break
            
            for p in negative_patterns:
                if re.search(p, full_text):
                    negative_claims.append(title)
                    break
        
        if positive_claims and negative_claims:
            gaps.append({
                'title': 'Contradictory Model Effectiveness Claims',
                'description': (
                    "Potential research gap within the uploaded papers: "
                    "Some papers show transformer/deep learning models significantly outperforming baselines, "
                    "while others suggest simpler methods are competitive. "
                    "A systematic comparison study could resolve this contradiction."
                ),
                'gap_type': 'contradiction',
                'supporting_papers': positive_claims + negative_claims,
                'frequency': len(positive_claims) + len(negative_claims),
            })
        
        return gaps
    
    def _find_underexplored_topics(self, papers: List[Dict]) -> List[Dict]:
        """Find topics mentioned but not deeply explored."""
        gaps = []
        future_mentions = []
        
        for paper in papers:
            sections = paper.get('sections', {})
            conclusion = sections.get('conclusion', '')
            full_text = paper.get('full_text', '')
            
            future_patterns = [
                r'(?i)future\s+(?:work|research|directions?)\s+(?:include|will|may|could|should)\s+([^.]+\.)',
                r'(?i)(?:in\s+the\s+future,?\s+)([^.]+\.)',
                r'(?i)(?:we\s+plan\s+to|we\s+intend\s+to)\s+([^.]+\.)',
            ]
            
            for pattern in future_patterns:
                matches = re.findall(pattern, conclusion or full_text[-3000:])
                for match in matches[:3]:
                    if len(match) > 20:
                        title = paper.get('metadata', {}).get('title') or paper.get('title') or 'Unknown'
                        future_mentions.append({
                            'paper': title,
                            'mention': match.strip()[:200],
                        })
        
        if future_mentions:
            gaps.append({
                'title': 'Future Research Directions Identified by Authors',
                'description': (
                    f"Potential research gap within the uploaded papers: "
                    f"The authors of {len(future_mentions)} papers explicitly suggest areas for future work. "
                    f"These represent opportunities acknowledged by domain experts."
                ),
                'gap_type': 'future_direction',
                'supporting_papers': list(set(m['paper'] for m in future_mentions)),
                'examples': [m['mention'] for m in future_mentions[:5]],
                'frequency': len(future_mentions),
            })
        
        return gaps
