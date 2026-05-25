"""
Table Extraction Service

Specialized table extraction for technical manuals.
"""

import json
import logging
from typing import Dict, List, Optional, Any

import pdfplumber

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class TableExtractor:
    """
    Table extraction service for industrial service manuals.
    
    Handles:
    - Error code tables
    - Diagnostic tables
    - Wiring tables
    - Parts tables
    - Maintenance schedules
    """
    
    def __init__(self):
        """Initialize table extractor."""
        self.enable_table_extraction = settings.enable_table_extraction
    
    def extract_tables(self, pdf_path: str) -> List[Dict]:
        """
        Extract all tables from PDF.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            List of extracted tables
        """
        logger.info(f"Extracting tables from {pdf_path}")
        
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    page_tables = page.extract_tables()
                    
                    if page_tables:
                        for table_idx, table in enumerate(page_tables):
                            # Only add non-empty tables
                            if self._is_valid_table(table):
                                table_data = {
                                    "page_number": page_num + 1,
                                    "table_index": table_idx,
                                    "data": table,
                                    "row_count": len(table),
                                    "col_count": len(table[0]) if table else 0,
                                    "table_type": self._detect_table_type(table),
                                }
                                tables.append(table_data)
                                logger.debug(
                                    f"Page {page_num + 1}, Table {table_idx}: "
                                    f"{len(table)} rows"
                                )
            
            logger.info(f"Extracted {len(tables)} tables")
            
        except Exception as e:
            logger.error(f"Table extraction failed: {str(e)}")
        
        return tables
    
    def extract_tables_from_page(self, page: Any, page_number: int) -> List[Dict]:
        """
        Extract tables from a single page.
        
        Args:
            page: pdfplumber page object
            page_number: Page number
            
        Returns:
            List of extracted tables
        """
        tables = []
        
        try:
            page_tables = page.extract_tables()
            
            if page_tables:
                for table_idx, table in enumerate(page_tables):
                    if self._is_valid_table(table):
                        table_data = {
                            "page_number": page_number,
                            "table_index": table_idx,
                            "data": table,
                            "row_count": len(table),
                            "col_count": len(table[0]) if table else 0,
                            "table_type": self._detect_table_type(table),
                        }
                        tables.append(table_data)
                        
        except Exception as e:
            logger.warning(f"Page table extraction failed: {str(e)}")
        
        return tables
    
    def _is_valid_table(self, table: List[List]) -> bool:
        """
        Check if table is valid (non-empty, has structure).
        """
        if not table or len(table) == 0:
            return False
        
        # Check if table has at least 2 rows
        if len(table) < 2:
            return False
        
        # Check if rows have content
        has_content = False
        for row in table:
            if row and any(cell and str(cell).strip() for cell in row):
                has_content = True
                break
        
        return has_content
    
    def _detect_table_type(self, table: List[List]) -> str:
        """
        Detect the type of table based on content.
        """
        if not table or len(table) == 0:
            return "unknown"
        
        # Flatten table for analysis
        flat_text = " ".join(
            str(cell).lower() 
            for row in table 
            for cell in row 
            if cell
        )
        
        # Error code table detection
        error_keywords = ["error", "code", "fault", "err", "description", "cause", "action"]
        if any(kw in flat_text for kw in error_keywords):
            return "error_code"
        
        # Wiring table detection
        wiring_keywords = ["wire", "connector", "pin", "color", "signal"]
        if any(kw in flat_text for kw in wiring_keywords):
            return "wiring"
        
        # Parts table detection
        parts_keywords = ["part", "number", "qty", "quantity", "item"]
        if any(kw in flat_text for kw in parts_keywords):
            return "parts"
        
        # Diagnostic table detection
        diagnostic_keywords = ["symptom", "diagnosis", "check", "test", "result"]
        if any(kw in flat_text for kw in diagnostic_keywords):
            return "diagnostic"
        
        # Maintenance table detection
        maintenance_keywords = ["maintenance", "interval", "hour", "service"]
        if any(kw in flat_text for kw in maintenance_keywords):
            return "maintenance"
        
        return "general"
    
    def format_table_as_text(self, table: List[List]) -> str:
        """
        Format table as readable text.
        """
        if not table:
            return ""
        
        lines = []
        
        for row in table:
            formatted_row = " | ".join(
                str(cell).strip() if cell else "" 
                for cell in row
            )
            lines.append(formatted_row)
        
        return "\n".join(lines)
    
    def extract_error_code_table(self, pdf_path: str) -> List[Dict]:
        """
        Extract specifically error code tables.
        """
        all_tables = self.extract_tables(pdf_path)
        
        error_tables = [
            table for table in all_tables 
            if table.get("table_type") == "error_code"
        ]
        
        return error_tables
    
    def extract_diagnostic_table(self, pdf_path: str) -> List[Dict]:
        """
        Extract specifically diagnostic tables.
        """
        all_tables = self.extract_tables(pdf_path)
        
        diagnostic_tables = [
            table for table in all_tables 
            if table.get("table_type") == "diagnostic"
        ]
        
        return diagnostic_tables