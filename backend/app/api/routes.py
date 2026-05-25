"""
API Routes

FastAPI endpoints for the RAG application.
"""

import logging
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.logging_config import get_logger, setup_logging

logger = get_logger(__name__)

# Initialize router
router = APIRouter()

# Application state (will be set by main.py)
app_state = {}


def init_app_state(state_dict):
    """Initialize application state."""
    global app_state
    app_state = state_dict


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


@router.get("/documents")
async def list_documents():
    """List all uploaded documents."""
    try:
        vector_db = app_state.get("vector_db_service")
        
        if not vector_db:
            return {"documents": []}
        
        doc_ids = vector_db.get_all_documents()
        
        documents = []
        for doc_id in doc_ids:
            chunks = vector_db.get_by_document(doc_id)
            
            if chunks:
                documents.append({
                    "id": doc_id,
                    "name": chunks[0].get("metadata", {}).get("document_name", "Unknown"),
                    "chunk_count": len(chunks),
                    "page_count": max(
                        int(c.get("metadata", {}).get("page_number", 0)) 
                        for c in chunks
                    ),
                })
        
        return {"documents": documents}
        
    except Exception as e:
        logger.error(f"List documents failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
):
    """
    Upload and process a service manual PDF.
    """
    logger.info(f"Received upload request: {file.filename}")
    
    try:
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Ensure upload directory exists
        upload_dir = Path(settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Save file
        file_path = upload_dir / f"{document_id}_{file.filename}"
        
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        
        logger.info(f"Saved file: {file_path}")
        
        # Process document
        await process_document(document_id, file.filename, str(file_path))
        
        return {
            "document_id": document_id,
            "filename": file.filename,
            "status": "processed",
            "message": "Document uploaded and processed successfully",
        }
        
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


async def process_document(document_id: str, filename: str, file_path: str):
    """
    Process uploaded document.
    
    Args:
        document_id: Document ID
        filename: Original filename
        file_path: Path to saved file
    """
    logger.info(f"Processing document: {document_id}")
    
    try:
        # Get services
        pdf_extractor = app_state.get("pdf_extractor")
        screenshot_service = app_state.get("screenshot_service")
        chunking_service = app_state.get("chunking_service")
        embedding_service = app_state.get("embedding_service")
        vector_db_service = app_state.get("vector_db_service")
        
        # Step 1: Extract text and content
        logger.info("Starting text extraction")
        extraction_results = pdf_extractor.extract(file_path, document_id)
        
        pages = extraction_results.get("pages", [])
        logger.info(f"Extracted {len(pages)} pages")
        
        # Step 2: Generate screenshots
        screenshots = []
        if screenshot_service:
            logger.info("Generating screenshots")
            screenshots = screenshot_service.extract_screenshots(
                file_path,
                document_id,
                filename,
            )
            logger.info(f"Generated {len(screenshots)} screenshots")
        
        # Step 3: Chunk text
        logger.info("Chunking text")
        chunks = chunking_service.chunk_pages(
            pages,
            document_id,
            filename,
        )
        
        # Add screenshot paths to chunks
        screenshot_map = {
            s["page_number"]: s["screenshot_path"] 
            for s in screenshots
        }
        
        for chunk in chunks:
            page_num = chunk.get("metadata", {}).get("page_number", 0)
            if page_num in screenshot_map:
                chunk["screenshot_path"] = screenshot_map[page_num]
        
        logger.info(f"Created {len(chunks)} chunks")
        
        # Step 4: Generate embeddings
        logger.info("Generating embeddings")
        texts = [chunk.get("text", "") for chunk in chunks]
        embeddings = await embedding_service.generate_embeddings(texts)
        
        logger.info(f"Generated {len(embeddings)} embeddings")
        
        # Step 5: Store in vector DB
        logger.info("Storing in vector database")
        vector_db_service.add_chunks(chunks, embeddings)
        
        logger.info(f"Document {document_id} processed successfully")
        
    except Exception as e:
        logger.error(f"Processing failed: {str(e)}")
        raise


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and its chunks."""
    try:
        vector_db_service = app_state.get("vector_db_service")
        screenshot_service = app_state.get("screenshot_service")
        
        # Delete from vector DB
        if vector_db_service:
            deleted = vector_db_service.delete_document(document_id)
            logger.info(f"Deleted {deleted} chunks")
        
        # Delete screenshots
        if screenshot_service:
            deleted = screenshot_service.delete_screenshots(document_id)
            logger.info(f"Deleted {deleted} screenshots")
        
        return {
            "document_id": document_id,
            "status": "deleted",
            "message": "Document deleted successfully",
        }
        
    except Exception as e:
        logger.error(f"Delete failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query")
async def query_documents(
    query: str = Query(..., description="User query"),
    top_k: Optional[int] = Query(None, description="Number of results"),
    include_screenshots: bool = Query(True, description="Include screenshots"),
):
    """
    Query the document knowledge base.
    """
    import time
    
    logger.info(f"Query received: {query}")
    
    start_time = time.time()
    
    try:
        # Get services
        retrieval_service = app_state.get("retrieval_service")
        answer_service = app_state.get("answer_service")
        screenshot_service = app_state.get("screenshot_service")
        
        #Retrieve chunks
        retrieved_chunks = await retrieval_service.retrieve(
            query=query,
            top_k=top_k,
        )
        
        logger.info(f"Retrieved {len(retrieved_chunks)} chunks")
        
        # Get screenshot directory
        screenshots_dir = str(Path("/data/screenshots"))
        
        #Generate answer
        answer = await answer_service.generate_answer(
            query=query,
            retrieved_chunks=retrieved_chunks,
            screenshots_dir=screenshots_dir,
        )
        
        query_time_ms = (time.time() - start_time) * 1000
        
        return {
            "direct_pdf_answer": answer["direct_pdf_answer"],
            "ai_answer": answer["ai_answer"],
            "sources": answer["sources"],
            "query_time_ms": query_time_ms,
        }
        
    except Exception as e:
        logger.error(f"Query failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query/error-code")
async def query_error_code(
    error_code: str = Query(..., description="Error code"),
):
    """
    Query specifically for an error code.
    """
    try:
        retrieval_service = app_state.get("retrieval_service")
        answer_service = app_state.get("answer_service")
        
        # Retrieve error code chunks
        chunks = await retrieval_service.retrieve_error_codes(error_code)
        
        # Generate answer
        answer = await answer_service.generate_answer(
            query=f"Error code {error_code}",
            retrieved_chunks=chunks,
            screenshots_dir="/data/screenshots",
        )
        
        return answer
        
    except Exception as e:
        logger.error(f"Error code query failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rebuild-index")
async def rebuild_index():
    """Rebuild the entire vector index."""
    try:
        vector_db_service = app_state.get("vector_db_service")
        
        if vector_db_service:
            vector_db_service.reset()
            logger.info("Vector index rebuilt")
        
        return {
            "status": "success",
            "message": "Vector index rebuilt successfully",
        }
        
    except Exception as e:
        logger.error(f"Rebuild failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clear-database")
async def clear_database():
    """Clear all data from the database."""
    try:
        vector_db_service = app_state.get("vector_db_service")
        
        if vector_db_service:
            vector_db_service.reset()
            
            # Clear uploads
            upload_dir = Path(settings.upload_dir)
            if upload_dir.exists():
                shutil.rmtree(upload_dir)
                upload_dir.mkdir(parents=True, exist_ok=True)
            
            # Clear screenshots
            screenshots_dir = Path("/data/screenshots")
            if screenshots_dir.exists():
                shutil.rmtree(screenshots_dir)
                screenshots_dir.mkdir(parents=True, exist_ok=True)
            
            logger.info("Database cleared")
        
        return {
            "status": "success",
            "message": "Database cleared successfully",
        }
        
    except Exception as e:
        logger.error(f"Clear failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_stats():
    """Get system statistics."""
    try:
        vector_db_service = app_state.get("vector_db_service")
        
        total_chunks = 0
        total_docs = 0
        
        if vector_db_service:
            total_chunks = vector_db_service.get_collection_count()
            total_docs = len(vector_db_service.get_all_documents())
        
        return {
            "total_chunks": total_chunks,
            "total_documents": total_docs,
        }
        
    except Exception as e:
        logger.error(f"Stats failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))