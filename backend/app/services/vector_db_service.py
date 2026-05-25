"""
Vector Database Service

ChromaDB integration for storing and retrieving embeddings.
"""

import logging
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class VectorDBService:
    """
    Vector database service using ChromaDB.
    """
    
    def __init__(self):
        """Initialize vector database service."""
        self.persist_directory = settings.chroma_persist_directory
        self.collection_name = "service_manual_chunks"
        
        # Create directory
        Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
        
        # Initialize client
        self._client = chromadb.Client(
            ChromaSettings(
                persist_directory=self.persist_directory,
                anonymized_telemetry=False,
            )
        )
        
        # Get or create collection
        self._collection = None
        self._ensure_collection()
    
    def _ensure_collection(self):
        """Ensure collection exists."""
        try:
            self._collection = self._client.get_collection(
                name=self.collection_name
            )
            logger.info(f"Using existing collection: {self.collection_name}")
        except Exception:
            self._collection = self._client.create_collection(
                name=self.collection_name,
                metadata={"description": "Service manual chunks"},
            )
            logger.info(f"Created new collection: {self.collection_name}")
    
    @property
    def collection(self):
        """Get collection."""
        if self._collection is None:
            self._ensure_collection()
        return self._collection
    
    def add_chunks(
        self,
        chunks: List[Dict],
        embeddings: List[List[float]],
    ) -> None:
        """
        Add chunks and embeddings to vector store.
        
        Args:
            chunks: List of chunk dictionaries
            embeddings: List of embedding vectors
        """
        logger.info(f"Adding {len(chunks)} chunks to vector store")
        
        if not chunks or not embeddings:
            logger.warning("No chunks or embeddings to add")
            return
        
        # Prepare data
        ids = [chunk.get("id", str(uuid.uuid4())) for chunk in chunks]
        documents = [chunk.get("text", "") for chunk in chunks]
        
        # Prepare metadatas
        metadatas = []
        for chunk in chunks:
            meta = chunk.get("metadata", {})
            
            # Flatten metadata for ChromaDB
            flat_meta = {
                "document_id": meta.get("document_id", ""),
                "document_name": meta.get("document_name", ""),
                "page_number": meta.get("page_number", 0),
                "section_heading": meta.get("section_heading", ""),
                "chunk_index": meta.get("chunk_index", 0),
                "extraction_source": meta.get("extraction_source", "text"),
                "has_table": str(meta.get("has_table", False)),
                "has_image": str(meta.get("has_image", False)),
                "is_error_code": str(meta.get("is_error_code", False)),
            }
            metadatas.append(flat_meta)
        
        # Add to collection
        try:
            self.collection.add(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )
            logger.info(f"Added {len(chunks)} chunks successfully")
        except Exception as e:
            logger.error(f"Failed to add chunks: {str(e)}")
            raise
    
    def query(
        self,
        query_embedding: List[float],
        n_results: int = 10,
        filter_document: Optional[str] = None,
        filter_page: Optional[int] = None,
    ) -> Dict:
        """
        Query vector store.
        
        Args:
            query_embedding: Query embedding
            n_results: Number of results
            filter_document: Filter by document ID
            filter_page: Filter by page number
            
        Returns:
            Query results
        """
        logger.info(f"Querying vector store with {n_results} results")
        
        # Build where clause
        where = {}
        if filter_document:
            where["document_id"] = filter_document
        if filter_page:
            where["page_number"] = filter_page
        
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where if where else None,
                include=["documents", "metadatas", "distances"],
            )
            
            logger.info(f"Query returned {len(results.get('ids', []))} results")
            
            return results
            
        except Exception as e:
            logger.error(f"Query failed: {str(e)}")
            raise
    
    def get_by_document(self, document_id: str) -> List[Dict]:
        """
        Get all chunks for a document.
        
        Args:
            document_id: Document ID
            
        Returns:
            List of chunks
        """
        try:
            results = self.collection.get(
                where={"document_id": document_id},
                include=["documents", "metadatas"],
            )
            
            chunks = []
            for i, doc_id in enumerate(results.get("ids", [])):
                chunks.append({
                    "id": doc_id,
                    "text": results["documents"][i],
                    "metadata": results["metadatas"][i],
                })
            
            return chunks
            
        except Exception as e:
            logger.error(f"Get by document failed: {str(e)}")
            raise
    
    def delete_document(self, document_id: str) -> int:
        """
        Delete all chunks for a document.
        
        Args:
            document_id: Document ID
            
        Returns:
            Number of deleted chunks
        """
        try:
            # Get chunks to delete
            chunks = self.get_by_document(document_id)
            chunk_ids = [chunk["id"] for chunk in chunks]
            
            if chunk_ids:
                self.collection.delete(ids=chunk_ids)
                logger.info(f"Deleted {len(chunk_ids)} chunks for document {document_id}")
            
            return len(chunk_ids)
            
        except Exception as e:
            logger.error(f"Delete document failed: {str(e)}")
            raise
    
    def get_all_documents(self) -> List[str]:
        """
        Get all unique document IDs.
        
        Returns:
            List of document IDs
        """
        try:
            results = self.collection.get()
            
            doc_ids = set()
            for meta in results.get("metadatas", []):
                if meta and "document_id" in meta:
                    doc_ids.add(meta["document_id"])
            
            return list(doc_ids)
            
        except Exception as e:
            logger.error(f"Get all documents failed: {str(e)}")
            return []
    
    def get_collection_count(self) -> int:
        """
        Get total chunk count.
        
        Returns:
            Number of chunks in collection
        """
        try:
            return self.collection.count()
        except Exception:
            return 0
    
    def reset(self):
        """Reset collection."""
        try:
            self._client.delete_collection(name=self.collection_name)
            logger.info("Collection deleted")
            self._ensure_collection()
        except Exception as e:
            logger.error(f"Reset failed: {str(e)}")