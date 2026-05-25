"""
PDF Extraction Service

Multi-layer PDF extraction with PyMuPDF, pdfplumber, and OCR fallback.
"""

import io
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import pdfplumber
from PIL import Image

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class PDFExtractor:
    """
    Hybrid PDF extraction service.
    
    Implements multi-layer extraction:
    1. PyMuPDF for structured text extraction
    2. pdfplumber for table extraction
    3. OCR fallback for scanned PDFs
    """
    
    def __init__(self):
        """Initialize PDF extractor."""
        self.extraction_strategy = settings.pdf_extraction_strategy
        self.enable_table_extraction = settings.enable_table_extraction
        self.enable_ocr_fallback = settings.enable_ocr_fallback
        self.error_patterns = settings.error_patterns_list
        
        # Compile error code patterns
        self.error_regexes = [re.compile(p, re.IGNORECASE) for p in self.error_patterns]
    
    def extract(
        self,
        pdf_path: str,
        document_id: str,
    ) -> Dict[str, any]:
        """
        Extract content from PDF using hybrid approach.
        
        Args:
            pdf_path: Path to PDF file
            document_id: Document ID for tracking
            
        Returns:
            Dictionary containing extracted content
        """
        logger.info(f"Starting PDF extraction for {pdf_path}")
        
        # Verify file exists
        if not Path(pdf_path).exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        results = {
            "document_id": document_id,
            "pages": [],
            "metadata": {},
            "error_codes": [],
            "tables": [],
            "images": [],
            "extraction_method": "hybrid",
        }
        
        try:
            # Try PyMuPDF extraction first
            pymupdf_results = self._extract_with_pymupdf(pdf_path)
            logger.info(f"PyMuPDF extracted {len(pymupdf_results)} pages")
            
            results["pages"] = pymupdf_results
            results["extraction_method"] = "pymupdf"
            
            # Check if extraction is empty, try pdfplumber
            if self._is_empty_extraction(pymupdf_results):
                logger.warning("PyMuPDF extraction empty, trying pdfplumber")
                pdfplumber_results = self._extract_with_pdfplumber(pdf_path)
                results["pages"] = pdfplumber_results
                results["extraction_method"] = "pdfplumber"
            
            # Check if still empty, try OCR
            if self._is_empty_extraction(results["pages"]) and self.enable_ocr_fallback:
                logger.warning("Text extraction empty, trying OCR fallback")
                ocr_results = self._extract_with_ocr(pdf_path)
                results["pages"] = ocr_results
                results["extraction_method"] = "ocr"
            
            # Extract metadata
            results["metadata"] = self._extract_metadata(pdf_path)
            
            # Extract error codes
            results["error_codes"] = self._find_error_codes(results["pages"])
            
            # Extract tables if enabled
            if self.enable_table_extraction:
                tables = self._extract_tables(pdf_path)
                results["tables"] = tables
                results["metadata"]["tables_extracted"] = len(tables)
            
            logger.info(
                f"Extraction completed: {len(results['pages'])} pages, "
                f"{len(results['error_codes'])} error codes, "
                f"{len(results['tables'])} tables"
            )
            
        except Exception as e:
            logger.error(f"PDF extraction failed: {str(e)}")
            raise
        
        return results
    
    def _extract_with_pymupdf(self, pdf_path: str) -> List[Dict]:
        """
        Extract content using PyMuPDF.
        """
        results = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Extract text
                text = page.get_text("text")
                
                # Extract blocks for better structure
                blocks = page.get_text("blocks")
                
                # Extract tables using page.get_tables()
                tables = page.find_tables()
                table_data = []
                for table in tables:
                    try:
                        table_data.append(table.extract())
                    except Exception:
                        pass
                
                # Extract images
                images = self._extract_images_from_page(page)
                
                page_result = {
                    "page_number": page_num + 1,
                    "text": text.strip(),
                    "blocks": blocks,
                    "tables": table_data,
                    "images": images,
                    "rotation": page.rotation,
                }
                
                results.append(page_result)
                
            doc.close()
            
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {str(e)}")
            raise
        
        return results
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> List[Dict]:
        """
        Extract content using pdfplumber.
        """
        results = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Extract text
                    text = page.extract_text() or ""
                    
                    # Extract tables
                    tables = page.extract_tables()
                    
                    # Extract images
                    images = []
                    if page.images:
                        images = page.images
                    
                    page_result = {
                        "page_number": page_num + 1,
                        "text": text.strip(),
                        "tables": tables,
                        "images": images,
                        "extraction_method": "pdfplumber",
                    }
                    
                    results.append(page_result)
                    
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {str(e)}")
            raise
        
        return results
    
    def _extract_with_ocr(self, pdf_path: str) -> List[Dict]:
        """
        Extract content using OCR for scanned PDFs.
        """
        from app.services.ocr_service import OCRService
        
        ocr_service = OCRService()
        return ocr_service.extract_from_pdf(pdf_path)
    
    def _extract_images_from_page(self, page: fitz.Page) -> List[Dict]:
        """
        Extract images from PyMuPDF page.
        """
        images = []
        
        try:
            image_list = page.get_images(full=True)
            
            for img_index, img in enumerate(image_list):
                xref = img[0]
                base_image = page.parent.extract_image(xref)
                
                images.append({
                    "index": img_index,
                    "xref": xref,
                    "width": base_image.width,
                    "height": base_image.height,
                    "colorspace": base_image.colorspace,
                    "bpc": base_image.bpc,
                })
                
        except Exception as e:
            logger.warning(f"Image extraction failed: {str(e)}")
        
        return images
    
    def _extract_metadata(self, pdf_path: str) -> Dict:
        """
        Extract PDF metadata.
        """
        metadata = {}
        
        try:
            doc = fitz.open(pdf_path)
            
            # Get basic metadata
            metadata["page_count"] = len(doc)
            metadata["metadata"] = doc.metadata
            
            # Get file size
            metadata["file_size"] = Path(pdf_path).stat().st_size
            
            doc.close()
            
        except Exception as e:
            logger.warning(f"Metadata extraction failed: {str(e)}")
        
        return metadata
    
    def _find_error_codes(self, pages: List[Dict]) -> List[str]:
        """
        Find error codes in extracted pages.
        """
        error_codes = []
        
        for page in pages:
            text = page.get("text", "")
            
            # Search for error codes using patterns
            for regex in self.error_regexes:
                matches = regex.findall(text)
                for match in matches:
                    if match not in error_codes:
                        error_codes.append(match)
        
        return error_codes
    
    def _extract_tables(self, pdf_path: str) -> List[Dict]:
        """
        Extract tables from PDF.
        """
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_tables = page.extract_tables()
                    
                    if page_tables:
                        for table_idx, table in enumerate(page_tables):
                            tables.append({
                                "page_number": page_num + 1,
                                "table_index": table_idx,
                                "table_data": table,
                            })
                            
        except Exception as e:
            logger.warning(f"Table extraction failed: {str(e)}")
        
        return tables
    
    def _is_empty_extraction(self, pages: List[Dict]) -> bool:
        """
        Check if extraction is effectively empty.
        """
        total_text = ""
        for page in pages:
            total_text += page.get("text", "")
        
        # Consider empty if less than 100 characters
        return len(total_text.strip()) < 100