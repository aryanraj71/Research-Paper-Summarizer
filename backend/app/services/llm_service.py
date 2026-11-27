"""
LLM integration service using LangChain.
Supports Gemini and Groq APIs with a local NLP fallback.
API keys are loaded from environment variables.
"""
import os
import json
import logging
import re
from typing import Dict, Any, List, Optional
from app.config import settings

logger = logging.getLogger(__name__)

# Try to import LLM providers
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False


class LLMService:
    """
    Modular LLM service with Gemini, Groq, and local fallback support.
    
    Provider selection is based on LLM_PROVIDER env variable:
    - 'gemini': Uses Google Gemini API (requires GEMINI_API_KEY)
    - 'groq': Uses Groq API (requires GROQ_API_KEY)
    - 'local': Uses extractive NLP fallback (no API key needed)
    """
    
    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()
        self._gemini_client = None
        self._groq_client = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize API clients based on configuration."""
        if self.provider == 'gemini' and GEMINI_AVAILABLE and settings.GEMINI_API_KEY:
            try:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self._gemini_client = genai.GenerativeModel('gemini-pro')
                logger.info("Gemini API client initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini client: {e}. Falling back to local.")
                self.provider = 'local'
        
        elif self.provider == 'groq' and GROQ_AVAILABLE and settings.GROQ_API_KEY:
            try:
                self._groq_client = Groq(api_key=settings.GROQ_API_KEY)
                logger.info("Groq API client initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Groq client: {e}. Falling back to local.")
                self.provider = 'local'
        
        else:
            if self.provider != 'local':
                logger.info(f"LLM provider '{self.provider}' not configured. Using local fallback.")
            self.provider = 'local'
    
    def _call_gemini(self, prompt: str) -> str:
        """Call Gemini API."""
        response = self._gemini_client.generate_content(prompt)
        return response.text
    
    def _call_groq(self, prompt: str, model: str = "mixtral-8x7b-32768") -> str:
        """Call Groq API."""
        completion = self._groq_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.3,
        )
        return completion.choices[0].message.content
    
    def _call_llm(self, prompt: str) -> Optional[str]:
        """Call the configured LLM provider."""
        try:
            if self.provider == 'gemini' and self._gemini_client:
                return self._call_gemini(prompt)
            elif self.provider == 'groq' and self._groq_client:
                return self._call_groq(prompt)
            else:
                return None
        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            return None
    
    def _parse_json_response(self, text: str) -> Optional[Dict]:
        """Extract and parse JSON from LLM response."""
        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Try to extract JSON block
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        return None
    
    def enhance_summary(self, text: str, paper_title: str = "") -> str:
        """
        Use LLM to improve readability of an extractive summary.
        Falls back to returning the original text if API unavailable.
        """
        if self.provider == 'local':
            return self._local_enhance_summary(text)
        
        prompt = f"""You are an academic writing assistant. 
Improve the readability and coherence of this research paper summary while preserving all technical accuracy.
Do not add information not present in the original. Do not fabricate results.
Paper title: {paper_title}

Summary to improve:
{text[:2000]}

Return only the improved summary text, no preamble."""
        
        result = self._call_llm(prompt)
        return result if result else text
    
    def _local_enhance_summary(self, text: str) -> str:
        """Local fallback: simple text cleanup."""
        # Remove redundant whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        # Ensure it ends with a period
        if text and not text.endswith('.'):
            text += '.'
        return text
    
    def extract_structured_info(self, text: str, paper_id: str) -> Dict[str, Any]:
        """
        Extract structured information from paper text using LLM.
        Falls back to pattern-based extraction.
        """
        if self.provider == 'local':
            return self._local_extract_structured_info(text)
        
        prompt = f"""Extract structured information from this research paper excerpt.
Return ONLY valid JSON with these exact keys:
{{
  "research_problem": "one sentence description of the problem being solved",
  "main_contribution": "one sentence describing the main contribution",
  "methodology_summary": "2-3 sentence description of methodology",
  "key_results": "one sentence about main quantitative results (use only results explicitly stated)",
  "limitations_found": "limitations explicitly mentioned by authors",
  "future_work": "future directions explicitly mentioned by authors"
}}
If information is not found in the text, use "Not found in paper" for that field.
Do not invent or hallucinate any numbers, datasets, or results.

Paper text (first 3000 chars):
{text[:3000]}"""
        
        response = self._call_llm(prompt)
        if response:
            parsed = self._parse_json_response(response)
            if parsed:
                return parsed
        
        return self._local_extract_structured_info(text)
    
    def _local_extract_structured_info(self, text: str) -> Dict[str, Any]:
        """Pattern-based structured extraction fallback."""
        result = {
            "research_problem": "Not found in paper",
            "main_contribution": "Not found in paper",
            "methodology_summary": "Not found in paper",
            "key_results": "Not found in paper",
            "limitations_found": "Not found in paper",
            "future_work": "Not found in paper",
        }
        
        # Problem extraction
        prob_match = re.search(
            r'(?i)(?:this paper|we)\s+(?:address|tackle|propose|present)\s+([^.]{20,200}\.)',
            text
        )
        if prob_match:
            result["research_problem"] = prob_match.group(1).strip()
        
        # Limitations
        lim_match = re.search(
            r'(?i)(?:limitation|drawback)\s+(?:is|are|include)\s+([^.]{20,200}\.)',
            text
        )
        if lim_match:
            result["limitations_found"] = lim_match.group(1).strip()
        
        # Future work
        future_match = re.search(
            r'(?i)(?:future\s+(?:work|research))\s+(?:will|may|include)\s+([^.]{20,200}\.)',
            text
        )
        if future_match:
            result["future_work"] = future_match.group(1).strip()
        
        return result
    
    def synthesize_comparison(
        self,
        papers_info: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Synthesize a cross-paper comparison narrative."""
        if self.provider == 'local':
            return self._local_synthesize_comparison(papers_info)
        
        summary_text = "\n".join([
            f"Paper {i+1}: {p.get('title', 'Unknown')}\n"
            f"Problem: {p.get('research_problem', 'N/A')}\n"
            f"Method: {p.get('methodology', 'N/A')}\n"
            f"Findings: {p.get('main_findings', 'N/A')}"
            for i, p in enumerate(papers_info[:5])
        ])
        
        prompt = f"""You are an academic research analyst.
Compare these research papers and provide:
1. Common themes and shared approaches
2. Key differences in methodology
3. Synthesis of findings
Return ONLY valid JSON:
{{
  "common_themes": ["theme1", "theme2"],
  "key_differences": "paragraph describing differences",
  "synthesized_findings": "paragraph synthesizing all findings",
  "research_landscape": "one paragraph overview of the research area covered"
}}

Papers:
{summary_text}"""
        
        response = self._call_llm(prompt)
        if response:
            parsed = self._parse_json_response(response)
            if parsed:
                return parsed
        
        return self._local_synthesize_comparison(papers_info)
    
    def _local_synthesize_comparison(self, papers_info: List[Dict]) -> Dict[str, Any]:
        """Local fallback comparison synthesis."""
        return {
            "common_themes": ["Research on related topics", "Empirical evaluation"],
            "key_differences": f"The {len(papers_info)} papers approach the problem using different methodologies and evaluate on different datasets.",
            "synthesized_findings": "Based on the uploaded papers, the research area shows active development with multiple approaches being explored.",
            "research_landscape": f"The {len(papers_info)} uploaded papers cover various aspects of the research topic.",
            "source": "local_analysis",
            "note": "LLM API not configured. Set LLM_PROVIDER=gemini or LLM_PROVIDER=groq with appropriate API key for enhanced analysis.",
        }
    
    def generate_research_gaps(
        self,
        papers_info: List[Dict],
        existing_gaps: List[Dict]
    ) -> List[Dict]:
        """Generate LLM-enhanced research gap suggestions."""
        if self.provider == 'local':
            return existing_gaps
        
        gap_descriptions = "\n".join([
            f"- {g.get('title', '')}: {g.get('description', '')[:100]}"
            for g in existing_gaps[:5]
        ])
        
        papers_summary = "\n".join([
            f"- {p.get('title', 'Unknown')}: {p.get('research_problem', '')[:100]}"
            for p in papers_info[:5]
        ])
        
        prompt = f"""Based on these research papers and identified gaps, suggest 3 additional research gaps.
Return ONLY valid JSON as a list:
[
  {{
    "title": "gap title",
    "description": "Potential research gap within the uploaded papers: detailed description",
    "gap_type": "llm_suggested",
    "supporting_papers": ["paper title 1"],
    "frequency": 0
  }}
]

Papers: {papers_summary}
Existing gaps: {gap_descriptions}"""
        
        response = self._call_llm(prompt)
        if response:
            try:
                json_match = re.search(r'\[.*\]', response, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group())
                    if isinstance(parsed, list):
                        return existing_gaps + parsed
            except Exception:
                pass
        
        return existing_gaps
    
    @property
    def is_llm_available(self) -> bool:
        """Check if a real LLM (not local fallback) is available."""
        return self.provider in ('gemini', 'groq')
    
    @property
    def provider_name(self) -> str:
        """Human-readable provider name."""
        names = {
            'gemini': 'Google Gemini',
            'groq': 'Groq',
            'local': 'Local NLP Fallback',
        }
        return names.get(self.provider, self.provider)
