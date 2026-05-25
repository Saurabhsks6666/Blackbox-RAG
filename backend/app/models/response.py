"""
Response Models

Pydantic models for API responses.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.query import QuerySource


class SourceCitation(BaseModel):
    """
    Source citation for answers.
    """
    chunk_id: str = Field(..., description="Chunk ID")
    document_name: str = Field(..., description="Document filename")
    page_number: int = Field(..., description="Page number")
    section: Optional[str] = Field(None, description="Section heading")
    text: str = Field(..., description="Citation text")
    screenshot_path: Optional[str] = Field(None, description="Screenshot path")
    similarity_score: float = Field(..., description="Similarity score")


class DirectPDFAnswerResponse(BaseModel):
    """
    Direct PDF answer response.
    """
    found: bool = Field(..., description="Whether answer was found in PDF")
    answer: Optional[str] = Field(None, description="Direct answer from PDF")
    error_code: Optional[str] = Field(None, description="Error code if present")
    issue_description: Optional[str] = Field(None, description="Issue description")
    causes: List[str] = Field(default_factory=list, description="Possible causes")
    corrective_actions: List[str] = Field(default_factory=list, description="Corrective actions")
    troubleshooting_steps: List[str] = Field(default_factory=list, description="Troubleshooting steps")
    source: Optional[SourceCitation] = Field(None, description="Source citation")
    not_found_message: Optional[str] = Field(None, description="Message when answer not found")


class AIAnswerResponse(BaseModel):
    """
    AI-generated answer response.
    """
    answer: str = Field(..., description="AI-generated answer")
    is_ai_generated: bool = Field(default=True, description="Marked as AI-generated")
    disclaimer: Optional[str] = Field(None, description="Disclaimer text")
    based_on_pdf: Bool = Field(default=False, description="Whether answer is based on PDF")
    sources_used: List[SourceCitation] = Field(default_factory=list, description="Sources used")


class AnswerResponse(BaseModel):
    """
    Combined answer response.
    """
    direct_pdf_answer: DirectPDFAnswerResponse = Field(..., description="Direct PDF answer")
    ai_answer: AIAnswerResponse = Field(..., description="AI-generated answer")
    sources: List[SourceCitation] = Field(default_factory=list, description="All sources")
    query_time_ms: float = Field(..., description="Query processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")