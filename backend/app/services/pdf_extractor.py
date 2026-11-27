"""
PDF text extraction service using PyMuPDF.
Handles text extraction, metadata extraction, section detection,
and graceful error handling for corrupted/password-protected PDFs.
"""
import fitz  # PyMuPDF
import re
import uuid
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import logging

logger = logging.getLogger(__name__)

class PDFExtractor:
    """Extracts text, metadata, and sections from research paper PDFs."""
    
    # Section header patterns
    SECTION_PATTERNS = {
        'abstract': r'(?i)\b(abstract)\b',
        'introduction': r'(?i)\b(1\.?\s*introduction|introduction)\b',
        'related_work': r'(?i)\b(related\s+work|literature\s+review|background)\b',
        'methodology': r'(?i)\b(method(ology)?|approach|proposed\s+method)\b',
        'experiments': r'(?i)\b(experiment(s|al\s+setup)?|evaluation)\b',
        'results': r'(?i)\b(results?|findings)\b',
        'conclusion': r'(?i)\b(conclusion(s)?|summary)\b',
        'references': r'(?i)\b(references?|bibliography)\b',
    }
    
    def extract_from_path(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text and metadata from a PDF file.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Dictionary with keys: full_text, metadata, sections, status, error
        """
        result = {
            'full_text': '',
            'metadata': {},
            'sections': {},
            'status': 'success',
            'error': None,
            'page_count': 0,
            'has_text': False,
        }
        
        try:
            doc = fitz.open(file_path)
        except fitz.FileDataError as e:
            result['status'] = 'corrupted'
            result['error'] = f"Corrupted PDF: {str(e)}"
            return result
        except Exception as e:
            result['status'] = 'error'
            result['error'] = str(e)
            return result
        
        # Check for password protection
        if doc.is_encrypted:
            result['status'] = 'password_protected'
            result['error'] = "PDF is password-protected. Please provide an unprotected version."
            doc.close()
            return result
        
        result['page_count'] = len(doc)
        
        # Extract text from all pages
        all_text = []
        for page_num in range(len(doc)):
            try:
                page = doc.load_page(page_num)
                text = page.get_text("text")
                if text.strip():
                    all_text.append(text)
            except Exception as e:
                logger.warning(f"Could not extract text from page {page_num}: {e}")
        
        full_text = '\n'.join(all_text)
        
        if not full_text.strip():
            result['status'] = 'no_text'
            result['error'] = "No extractable text found. This may be a scanned PDF requiring OCR."
            result['has_text'] = False
            doc.close()
            return result
        
        result['has_text'] = True
        result['full_text'] = full_text
        
        # Extract metadata
        result['metadata'] = self._extract_metadata(doc, full_text)
        
        # Detect sections
        result['sections'] = self._detect_sections(full_text)
        
        doc.close()
        return result
    
    def _extract_metadata(self, doc: fitz.Document, full_text: str) -> Dict[str, Any]:
        """Extract paper metadata from PDF metadata and text heuristics."""
        pdf_meta = doc.metadata
        metadata = {
            'title': None,
            'authors': None,
            'year': None,
            'abstract': None,
            'keywords': None,
        }
        
        # Try PDF metadata first if meaningful
        meta_title = pdf_meta.get('title', '').strip()
        if meta_title and meta_title.lower() not in ('(anonymous)', 'untitled', 'none', 'unknown'):
            metadata['title'] = meta_title
        if pdf_meta.get('author') and pdf_meta.get('author').lower() not in ('(anonymous)', 'untitled', 'none', 'unknown'):
            metadata['authors'] = pdf_meta['author'].strip()
        
        # Heuristic: title is usually in first lines of text
        lines = full_text.strip().split('\n')
        non_empty_lines = [l.strip() for l in lines[:30] if l.strip()]
        
        if not metadata['title'] and non_empty_lines:
            for line in non_empty_lines[:5]:
                if len(line) > 10 and not line.startswith(('http', 'arXiv', 'doi')):
                    metadata['title'] = line
                    break
        
        # Extract year using regex
        year_match = re.search(r'\b(19|20)\d{2}\b', full_text[:3000])
        if year_match:
            metadata['year'] = year_match.group()
        
        # Extract abstract
        abstract_match = re.search(
            r'(?i)abstract[:\s]*\n?(.*?)(?=\n\s*(?:1\.?\s*introduction|keywords|index terms))',
            full_text, re.DOTALL
        )
        if abstract_match:
            abstract_text = abstract_match.group(1).strip()
            metadata['abstract'] = abstract_text[:2000]  # Limit abstract length
        
        # Extract keywords
        keywords_match = re.search(
            r'(?i)(?:keywords?|index terms?)[:\s]*([^\n]+(?:\n[^\n]+){0,3})',
            full_text
        )
        if keywords_match:
            metadata['keywords'] = keywords_match.group(1).strip()
        
        return metadata
    
    def _detect_sections(self, full_text: str) -> Dict[str, str]:
        """Detect and extract standard academic paper sections."""
        sections = {}
        lines = full_text.split('\n')
        
        section_positions = {}
        for i, line in enumerate(lines):
            stripped = line.strip()
            if len(stripped) < 3 or len(stripped) > 100:
                continue
            for section_name, pattern in self.SECTION_PATTERNS.items():
                if re.search(pattern, stripped):
                    if section_name not in section_positions:
                        section_positions[section_name] = i
        
        # Extract text between sections
        section_names = list(section_positions.keys())
        positions = list(section_positions.values())
        
        for idx, (name, pos) in enumerate(zip(section_names, positions)):
            if idx + 1 < len(section_names):
                next_pos = positions[idx + 1]
                content = '\n'.join(lines[pos:next_pos])
            else:
                content = '\n'.join(lines[pos:pos + 200])  # Limit last section
            
            # Clean section content (remove the header line itself)
            section_lines = content.split('\n')[1:]
            cleaned = '\n'.join(section_lines).strip()
            if cleaned:
                sections[name] = cleaned[:5000]  # Limit section size
        
        return sections
    
    def extract_references(self, full_text: str) -> List[str]:
        """Extract reference list from paper text."""
        references = []
        ref_match = re.search(r'(?i)references?\s*\n(.*)', full_text, re.DOTALL)
        if ref_match:
            ref_text = ref_match.group(1)
            # Split by numbered references [1], [2] or 1. 2.
            refs = re.split(r'\n\s*(?:\[\d+\]|\d+\.)\s+', ref_text)
            references = [r.strip() for r in refs if len(r.strip()) > 20][:50]
        return references
