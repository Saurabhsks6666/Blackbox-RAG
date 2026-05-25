"""
Chunking Service

Intelligent text chunking for industrial manuals.
"""

import logging
import re
import uuid
from typing import Dict, List, Optional, Tuple

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class ChunkingService:
    """
    Intelligent chunking service for service manuals.
    
    Features:
    - Section-aware chunking
    - Preserve technical meaning
    - Keep troubleshooting tables together
    - Handle overlapping context
    - Preserve error code context
    """
    
    def __init__(self):
        """Initialize chunking service."""
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
        self.min_chunk_length = settings.min_chunk_length
        self.section_aware_chunking = settings.section_aware_chunking
        self.error_patterns = settings.error_patterns_list
        self.warning_patterns = settings.warning_patterns_list
        
        # Compile patterns
        self.error_regexes = [re.compile(p, re.IGNORECASE) for p in self.error_patterns]
        self.warning_regexes = [re.compile(p, re.IGNORECASE) for p in self.warning_patterns]
        
        # Section patterns
        self.section_patterns = [
            re.compile(r"^(?:CHAPTER|SECTION)\s+\d+", re.IGNORECASE),
            re.compile(r"^\d+\.\s+[A-Z]", re.IGNORECASE),
            re.compile(r"^[A-Z][A-Z\s]+:$", re.IGNORECASE),
            re.compile(r"^={3,}$", re.IGNORECASE),
            re.compile(r"^-{3,}$", re.IGNORECASE),
        ]
    
    def chunk_pages(
        self,
        pages: List[Dict],
        document_id: str,
        document_name: str,
    ) -> List[Dict]:
        """
        Chunk all pages from extracted text.
        
        Args:
            pages: List of page results from extraction
            document_id: Document ID
            document_name: Document name
            
        Returns:
            List of chunks
        """
        logger.info(f"Chunking {len(pages)} pages")
        
        chunks = []
        
        for page in pages:
            page_num = page.get("page_number", 0)
            text = page.get("text", "")
            tables = page.get("tables", [])
            
            if not text.strip():
                continue
            
            # Extract section heading if available
            section_heading = self._extract_section_heading(text)
            
            # Chunk the page
            page_chunks = self.chunk_text(
                text=text,
                document_id=document_id,
                document_name=document_name,
                page_number=page_num,
                section_heading=section_heading,
                tables=tables,
            )
            
            chunks.extend(page_chunks)
        
        logger.info(f"Created {len(chunks)} chunks")
        
        return chunks
    
    def chunk_text(
        self,
        text: str,
        document_id: str,
        document_name: str,
        page_number: int,
        section_heading: Optional[str] = None,
        tables: Optional[List] = None,
        metadata: Optional[Dict] = None,
    ) -> List[Dict]:
        """
        Chunk text with awareness of technical structure.
        
        Args:
            text: Text to chunk
            document_id: Document ID
            document_name: Document name
            page_number: Page number
            section_heading: Current section heading
            tables: Table data if available
            metadata: Additional metadata
            
        Returns:
            List of chunks
        """
        chunks = []
        
        # Preprocess text
        text = self._preprocess_text(text)
        
        if self.section_aware_chunking:
            # Section-aware chunking
            chunks = self._section_aware_chunk(
                text,
                document_id,
                document_name,
                page_number,
                section_heading,
            )
        else:
            # Simple chunking with overlap
            chunks = self._simple_chunk(
                text,
                document_id,
                document_name,
                page_number,
                section_heading,
            )
        
        # Process tables
        if tables:
            for chunk in chunks:
                chunk["has_table"] = True
                chunk["table_data"] = self._format_tables(tables)
        
        # Add metadata
        for chunk in chunks:
            if metadata:
                chunk["metadata"].update(metadata)
            
            # Detect error codes
            content = chunk.get("text", "")
            error_codes = self._find_error_codes(content)
            chunk["is_error_code"] = len(error_codes) > 0
            chunk["error_codes"] = error_codes
        
        return chunks
    
    def _preprocess_text(self, text: str) -> str:
        """
        Preprocess text for chunking.
        """
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Fix common PDF extraction issues
        text = text.replace('\x00', '')
        text = text.replace('\r\n', '\n')
        
        return text.strip()
    
    def _extract_section_heading(self, text: str) -> Optional[str]:
        """
        Extract section heading from text.
        """
        lines = text.split('\n')
        
        for line in lines[:5]:  # Check first few lines
            line = line.strip()
            
            for pattern in self.section_patterns:
                if pattern.match(line):
                    return line
        
        return None
    
    def _section_aware_chunk(
        self,
        text: str,
        document_id: str,
        document_name: str,
        page_number: int,
        section_heading: Optional[str],
    ) -> List[Dict]:
        """
        Section-aware chunking that preserves technical structure.
        """
        chunks = []
        
        # Split into paragraphs first
        paragraphs = self._split_into_paragraphs(text)
        
        current_chunk = ""
        chunk_index = 0
        
        for para in paragraphs:
            # Check if adding this paragraph would exceed chunk size
            if len(current_chunk) + len(para) > self.chunk_size:
                # Save current chunk if not empty
                if current_chunk.strip():
                    chunk = self._create_chunk(
                        current_chunk,
                        document_id,
                        document_name,
                        page_number,
                        section_heading,
                        chunk_index,
                    )
                    chunks.append(chunk)
                    chunk_index += 1
                
                # Start new chunk with overlap
                if self.chunk_overlap > 0:
                    current_chunk = self._get_overlap_text(current_chunk)
                else:
                    current_chunk = ""
            
            # Add paragraph
            current_chunk += para + "\n\n"
        
        # Save remaining chunk
        if current_chunk.strip():
            chunk = self._create_chunk(
                current_chunk,
                document_id,
                document_name,
                page_number,
                section_heading,
                chunk_index,
            )
            chunks.append(chunk)
        
        return chunks
    
    def _simple_chunk(
        self,
        text: str,
        document_id: str,
        document_name: str,
        page_number: int,
        section_heading: Optional[str] = None,
    ) -> List[Dict]:
        """
        Simple chunking with fixed size and overlap.
        """
        chunks = []
        
        start = 0
        chunk_index = 0
        
        while start < len(text):
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence ending
                for punct in ['. ', '.\n', '! ', '?\n']:
                    last_punct = text.rfind(punct, start, end)
                    if last_punct > start:
                        end = last_punct + 1
            
            chunk_text = text[start:end].strip()
            
            if len(chunk_text) >= self.min_chunk_length:
                chunk = self._create_chunk(
                    chunk_text,
                    document_id,
                    document_name,
                    page_number,
                    section_heading,
                    chunk_index,
                )
                chunks.append(chunk)
                chunk_index += 1
            
            # Move start with overlap
            start = end - self.chunk_overlap
            if start < 0:
                start = 0
        
        return chunks
    
    def _split_into_paragraphs(self, text: str) -> List[str]:
        """
        Split text into paragraphs.
        """
        paragraphs = []
        
        # Split on double newlines or single newlines with space
        parts = re.split(r'\n\s*\n|\n(?=[A-Z])', text)
        
        for part in parts:
            part = part.strip()
            if part:
                paragraphs.append(part)
        
        # If single paragraph, try to split by sentences
        if len(paragraphs) == 1 and len(text) > self.chunk_size:
            # Split by common delimiters
            parts = re.split(r'(?<=[.;])\s+', text)
            paragraphs = [p.strip() for p in parts if p.strip()]
        
        return paragraphs
    
    def _get_overlap_text(self, text: str) -> str:
        """
        Get overlap text from end of previous chunk.
        """
        if len(text) <= self.chunk_overlap:
            return text
        
        # Get last characters
        overlap_text = text[-self.chunk_overlap:]
        
        # Try to start at sentence boundary
        for punct in ['. ', '! ', '? ']:
            pos = overlap_text.find(punct)
            if pos > 0:
                return overlap_text[pos + 2:]
        
        return overlap_text
    
    def _create_chunk(
        self,
        text: str,
        document_id: str,
        document_name: str,
        page_number: int,
        section_heading: Optional[str],
        chunk_index: int,
    ) -> Dict:
        """
        Create a chunk object.
        """
        chunk_id = str(uuid.uuid4())
        
        return {
            "id": chunk_id,
            "text": text,
            "metadata": {
                "document_id": document_id,
                "document_name": document_name,
                "page_number": page_number,
                "section_heading": section_heading,
                "chunk_index": chunk_index,
                "extraction_source": "text",
            }
        }
    
    def _format_tables(self, tables: List) -> str:
        """
        Format table data as string.
        """
        lines = []
        
        for table in tables:
            for row in table:
                line = " | ".join(str(cell) if cell else "" for cell in row)
                lines.append(line)
        
        return "\n".join(lines)
    
    def _find_error_codes(self, text: str) -> List[str]:
        """
        Find error codes in text.
        """
        error_codes = []
        
        for regex in self.error_regexes:
            matches = regex.findall(text)
            for match in matches:
                if match not in error_codes:
                    error_codes.append(match)
        
        return error_codes
    
    def _contains_error_code(self, chunk: Dict) -> bool:
        """
        Check if chunk contains error code.
        """
        text = chunk.get("text", "")
        return len(self._find_error_codes(text)) > 0