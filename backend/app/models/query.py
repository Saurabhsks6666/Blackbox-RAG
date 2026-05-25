"""
Query Models

Pydantic models for query handling.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class QuerySource(BaseModel):
    """
    Query source/reference.
    """
    chunk_id: str = Field(..., description="Chunk ID")
    document_id: str = Field(..., description="Document ID")
    document_name: str = Field(..., description="Document filename")
    page_number: int = Field(..., description="Page number")
    section_heading: Optional[str] = Field(None, description="Section heading")
    text: str = Field(..., description="Retrieved text")
    screenshot_path: Optional[str] = Field(None, description="Screenshot file path")
    similarity_score: float = Field(..., description="Similarity score")
    is_error_code: bool = Field(default=False, description="Whether source is error code")
    error_code: Optional[str] = Field(None, description="Error code if present")


class QueryRequest(BaseModel):
    """
    Query request model.
    """
    query: str = Field(..., description="User query text")
    top_k: Optional[int] = Field(None, description="Number of results to retrieve")
    include_screenshots: bool = Field(default=True, description="Include screenshot paths")
    filter_document: Optional[str] = Field(None, description="Filter by document ID")
    filter_page: Optional[int] = Field(None, description="Filter by page number")
    use_semantic_search: bool = Field(default=True, description="Use semantic search")
    
    class Config:
        """Pydantic config."""
        json_schema_extra = {
            "example": {
                "query": "Error code 13 solution for hydraulic pump",
                "top_k": 10,
                "include_screenshots": True,
                "use_semantic_search": True
            }
        }