"""
Main Application

FastAPI application for Industrial Service Manual RAG.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.logging_config import get_logger, setup_logging

# Setup logging first
setup_logging()
logger = get_logger(__name__)

# Import services
from app.services.pdf_extractor import PDFExtractor
from app.services.ocr_service import OCRService
from app.services.table_extractor import TableExtractor
from app.services.screenshot_service import ScreenshotService
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.vector_db_service import VectorDBService
from app.services.retrieval_service import RetrievalService
from app.services.answer_service import AnswerService
from app.services.llm_service import LLMService

# Import routes
from app.api.routes import init_app_state, router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    """
    # Startup
    logger.info("Starting Industrial Service Manual RAG Application")
    
    # Initialize services
    pdf_extractor = PDFExtractor()
    ocr_service = OCRService()
    table_extractor = TableExtractor()
    screenshot_service = ScreenshotService()
    chunking_service = ChunkingService()
    embedding_service = EmbeddingService()
    vector_db_service = VectorDBService()
    llm_service = LLMService()
    retrieval_service = RetrievalService(
        vector_db_service,
        embedding_service,
    )
    answer_service = AnswerService(llm_service)
    
    # Store in app state
    app.state.pdf_extractor = pdf_extractor
    app.state.ocr_service = ocr_service
    app.state.table_extractor = table_extractor
    app.state.screenshot_service = screenshot_service
    app.state.chunking_service = chunking_service
    app.state.embedding_service = embedding_service
    app.state.vector_db_service = vector_db_service
    app.state.llm_service = llm_service
    app.state.retrieval_service = retrieval_service
    app.state.answer_service = answer_service
    
    # Initialize API routes with state
    init_app_state({
        "pdf_extractor": pdf_extractor,
        "ocr_service": ocr_service,
        "table_extractor": table_extractor,
        "screenshot_service": screenshot_service,
        "chunking_service": chunking_service,
        "embedding_service": embedding_service,
        "vector_db_service": vector_db_service,
        "llm_service": llm_service,
        "retrieval_service": retrieval_service,
        "answer_service": answer_service,
    })
    
    logger.info("Services initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    
    # Close services
    await embedding_service.close()
    await llm_service.close()


# Create FastAPI application
app = FastAPI(
    title="Industrial Service Manual RAG",
    description="Production-ready RAG for industrial service manuals",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(router, prefix="/api", tags=["API"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Industrial Service Manual RAG",
        "version": "1.0.0",
        "status": "running",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
    )