"""
OCR Service

Tesseract OCR for scanned PDF extraction.
"""

import io
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional

import pytesseract
from pdf2image import convert_from_path
from PIL import Image

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class OCRService:
    """
    OCR service using Tesseract for scanned PDF extraction.
    """
    
    def __init__(self):
        """Initialize OCR service."""
        self.ocr_lang = settings.ocr_lang
        self.ocr_dpi = settings.ocr_dpi
        self.error_patterns = settings.error_patterns_list
        self.error_regexes = [re.compile(p, re.IGNORECASE) for p in self.error_patterns]
    
    def extract_from_pdf(self, pdf_path: str) -> List[Dict]:
        """
        Extract text from scanned PDF using OCR.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            List of page results
        """
        logger.info(f"Starting OCR extraction for {pdf_path}")
        
        results = []
        
        try:
            # Convert PDF to images
            images = convert_from_path(
                pdf_path,
                dpi=self.ocr_dpi,
                fmt="png",
                first_page=None,
                last_page=None,
            )
            
            logger.info(f"Converted {len(images)} pages to images")
            
            # Process each image
            for page_num, image in enumerate(images):
                text = self._extract_text_from_image(image)
                
                page_result = {
                    "page_number": page_num + 1,
                    "text": text,
                    "extraction_method": "ocr",
                }
                
                results.append(page_result)
                
                logger.debug(f"OCR completed for page {page_num + 1}")
            
        except Exception as e:
            logger.error(f"OCR extraction failed: {str(e)}")
            raise
        
        return results
    
    def _extract_text_from_image(self, image: Image.Image) -> str:
        """
        Extract text from a single image.
        """
        try:
            # Preprocess image
            image = self._preprocess_image(image)
            
            # Perform OCR
            text = pytesseract.image_to_string(
                image,
                lang=self.ocr_lang,
                config=self._get_tesseract_config(),
            )
            
            return text.strip()
            
        except Exception as e:
            logger.warning(f"Image OCR failed: {str(e)}")
            return ""
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image for better OCR results.
        """
        from PIL import ImageEnhance, ImageFilter
        
        # Convert to grayscale if needed
        if image.mode != "L":
            image = image.convert("L")
        
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.5)
        
        # Sharpen
        enhancer = ImageEnhance.Sharpness(image)
        image = enhancer.enhance(1.5)
        
        # Apply slight blur to reduce noise
        image = image.filter(ImageFilter.SMOOTH)
        
        return image
    
    def _get_tesseract_config(self) -> str:
        """
        Get Tesseract configuration.
        """
        return (
            "--psm 6 "  # Assume uniform block of text
            "--oem 3 "  # Use LSTM + legacy
            f"-l {self.ocr_lang}"
        )
    
    def extract_from_image_file(self, image_path: str) -> str:
        """
        Extract text from an image file.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Extracted text
        """
        logger.info(f"Extracting text from image: {image_path}")
        
        try:
            image = Image.open(image_path)
            text = self._extract_text_from_image(image)
            
            logger.info(f"Extracted {len(text)} characters")
            
            return text
            
        except Exception as e:
            logger.error(f"Image OCR failed: {str(e)}")
            raise
    
    def find_error_codes(self, text: str) -> List[str]:
        """
        Find error codes in OCR text.
        """
        error_codes = []
        
        for regex in self.error_regexes:
            matches = regex.findall(text)
            for match in matches:
                if match not in error_codes:
                    error_codes.append(match)
        
        return error_codes