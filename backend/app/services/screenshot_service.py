"""
Screenshot Extraction Service

Extract high-quality page screenshots from PDFs.
"""

import io
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import fitz  # PyMuPDF
from PIL import Image

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class ScreenshotService:
    """
    Screenshot extraction service for PDF pages.
    
    Generates high-quality screenshots for:
    - Wiring diagrams
    - Harness diagrams
    - Hydraulic layouts
    - Controller screenshots
    - Parts diagrams
    """
    
    def __init__(self):
        """Initialize screenshot service."""
        self.screenshot_dpi = settings.screenshot_dpi
        self.screenshot_format = settings.screenshot_format
        self.screenshot_quality = settings.screenshot_quality
        self.enable_screenshot_extraction = settings.enable_screenshot_extraction
        
        # Create screenshots directory
        self.screenshots_dir = Path("/data/screenshots")
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
    
    def extract_screenshots(
        self,
        pdf_path: str,
        document_id: str,
        document_name: str,
    ) -> List[Dict]:
        """
        Extract screenshots from all pages of PDF.
        
        Args:
            pdf_path: Path to PDF file
            document_id: Document ID
            document_name: Document name
            
        Returns:
            List of screenshot metadata
        """
        logger.info(f"Extracting screenshots from {pdf_path}")
        
        if not self.enable_screenshots_extraction:
            logger.info("Screenshot extraction disabled")
            return []
        
        screenshots = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Generate screenshot
                screenshot_path = self._generate_screenshot(
                    page,
                    document_id,
                    document_name,
                    page_num + 1,
                )
                
                if screenshot_path:
                    screenshots.append({
                        "document_id": document_id,
                        "document_name": document_name,
                        "page_number": page_num + 1,
                        "screenshot_path": screenshot_path,
                        "dpi": self.screenshot_dpi,
                        "format": self.screenshot_format,
                    })
            
            doc.close()
            
            logger.info(f"Extracted {len(screenshots)} screenshots")
            
        except Exception as e:
            logger.error(f"Screenshot extraction failed: {str(e)}")
        
        return screenshots
    
    def _generate_screenshot(
        self,
        page: fitz.Page,
        document_id: str,
        document_name: str,
        page_number: int,
    ) -> Optional[str]:
        """
        Generate screenshot for a single page.
        """
        try:
            # Get page dimensions
            rect = page.rect
            
            # Calculate zoom for desired DPI
            # PyMuPDF uses 72 DPI as baseline
            zoom = self.screenshot_dpi / 72.0
            
            # Create matrix for rendering
            mat = fitz.Matrix(zoom, zoom)
            
            # Render page to pixmap
            pix = page.get_pixmap(matrix=mat, alpha=False)
            
            # Convert to PIL Image
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            # Create filename
            safe_name = self._sanitize_filename(document_name)
            filename = f"{document_id}_{safe_name}_page_{page_number}.{self.screenshot_format}"
            
            # Save image
            screenshot_path = self.screenshots_dir / filename
            
            # Handle format
            if self.screenshot_format.lower() == "jpg":
                img.save(screenshot_path, "JPEG", quality=self.screenshot_quality)
            else:
                img.save(screenshot_path, "PNG")
            
            logger.debug(f"Generated screenshot: {screenshot_path}")
            
            return str(screenshot_path)
            
        except Exception as e:
            logger.warning(f"Screenshot generation failed for page {page_number}: {str(e)}")
            return None
    
    def get_screenshot(
        self,
        pdf_path: str,
        page_number: int,
        document_id: str,
        document_name: str,
    ) -> Optional[str]:
        """
        Get screenshot for a specific page.
        
        Args:
            pdf_path: Path to PDF file
            page_number: Page number (1-indexed)
            document_id: Document ID
            document_name: Document name
            
        Returns:
            Screenshot file path
        """
        logger.info(f"Getting screenshot for page {page_number}")
        
        try:
            doc = fitz.open(pdf_path)
            
            # Check page bounds
            if page_number < 1 or page_number > len(doc):
                logger.warning(f"Page {page_number} out of bounds")
                return None
            
            page = doc[page_number - 1]
            
            # Generate screenshot
            screenshot_path = self._generate_screenshot(
                page,
                document_id,
                document_name,
                page_number,
            )
            
            doc.close()
            
            return screenshot_path
            
        except Exception as e:
            logger.error(f"Screenshot retrieval failed: {str(e)}")
            return None
    
    def extract_image_regions(
        self,
        pdf_path: str,
        document_id: str,
    ) -> List[Dict]:
        """
        Extract image regions from PDF pages.
        
        Args:
            pdf_path: Path to PDF file
            document_id: Document ID
            
        Returns:
            List of extracted images
        """
        logger.info(f"Extracting image regions from {pdf_path}")
        
        images = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Get images from page
                image_list = page.get_images(full=True)
                
                for img_index, img in enumerate(image_list):
                    xref = img[0]
                    
                    try:
                        base_image = page.parent.extract_image(xref)
                        image_bytes = base_image.image
                        
                        # Create unique filename
                        filename = f"{document_id}_img_p{page_num + 1}_{img_index}.png"
                        image_path = self.screenshots_dir / filename
                        
                        # Save image
                        with open(image_path, "wb") as f:
                            f.write(image_bytes)
                        
                        images.append({
                            "document_id": document_id,
                            "page_number": page_num + 1,
                            "image_index": img_index,
                            "image_path": str(image_path),
                            "width": base_image.width,
                            "height": base_image.height,
                        })
                        
                    except Exception as e:
                        logger.warning(f"Image extraction failed: {str(e)}")
            
            doc.close()
            
            logger.info(f"Extracted {len(images)} images")
            
        except Exception as e:
            logger.error(f"Image region extraction failed: {str(e)}")
        
        return images
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename for safe storage.
        """
        # Remove extension
        name = Path(filename).stem
        
        # Replace invalid characters
        name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
        
        # Limit length
        if len(name) > 50:
            name = name[:50]
        
        return name
    
    def delete_screenshots(self, document_id: str) -> int:
        """
        Delete all screenshots for a document.
        
        Args:
            document_id: Document ID
            
        Returns:
            Number of files deleted
        """
        deleted = 0
        
        try:
            for file in self.screenshots_dir.glob(f"{document_id}_*"):
                file.unlink()
                deleted += 1
            
            logger.info(f"Deleted {deleted} screenshots for document {document_id}")
            
        except Exception as e:
            logger.warning(f"Screenshot deletion failed: {str(e)}")
        
        return deleted