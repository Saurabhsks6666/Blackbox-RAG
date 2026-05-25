"""
Chunk Models

Pydantic models for document chunks.
"""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ChunkMetadata(BaseModel):
    """
    Chunk metadata.
    """
    document_id: str = Field(..., description="Document ID")
    document_name: str = Field(..., description="Document filename")
    page_number: int = Field(..., description="Page number")
    section_heading: Optional[str] = Field(None, description="Section heading")
    chunk_index: int = Field(..., description="Chunk index within page")
    extraction_source: str = Field(default="pymupdf", description="Extraction source: pymupdf, pdfplumber, ocr")
    has_table: bool = Field(default=False, description="Whether chunk contains table data")
    has_image: bool = Field(default=False, description="Whether chunk contains image reference")
    is_error_code: bool = Field(default=False, description="Whether chunk contains error code")
    error_codes: List[str] = Field(default_factory=list, description="Error codes found in chunk")
    table_data: Optional[str] = Field(None, description="Extracted table data")


class Chunk(BaseModel):
    """
    Document chunk model.
    """
    id: str = Field(..., description="Chunk ID")
    text: str = Field(..., description="Chunk text content")
    embedding: Optional[List[float]] = Field(None, description="Embedding vector")
    metadata: ChunkMetadata = Field(..., description="Chunk metadata")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    
    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }