"""
Document Models

Pydantic models for document management.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ProcessingStatus(str, Enum):
    """
    Document processing status.
    """
    PENDING = "pending"
    PROCESSING = "processing"
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentMetadata(BaseModel):
    """
    Document metadata.
    """
    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes")
    page_count: int = Field(..., description="Number of pages")
    extraction_method: str = Field(default="hybrid", description="Extraction method used")
    error_codes_found: List[str] = Field(default_factory=list, description="Error codes found in document")
    tables_extracted: int = Field(default=0, description="Number of tables extracted")
    images_extracted: int = Field(default=0, description="Number of images extracted")
    processed_at: Optional[datetime] = Field(None, description="Processing completion time")


class Document(BaseModel):
    """
    Document model.
    """
    id: str = Field(..., description="Document ID")
    filename: str = Field(..., description="Original filename")
    file_path: str = Field(..., description="Saved file path")
    file_hash: str = Field(..., description="File hash for deduplication")
    status: ProcessingStatus = Field(default=ProcessingStatus.PENDING, description="Processing status")
    error_message: Optional[str] = Field(None, description="Error message if processing failed")
    metadata: Optional[DocumentMetadata] = Field(None, description="Document metadata")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }