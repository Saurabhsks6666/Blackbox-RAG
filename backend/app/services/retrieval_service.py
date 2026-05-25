"""
Retrieval Service

Semantic retrieval with hybrid search and error-code awareness.
"""

import logging
import re
from typing import Dict, List, Optional, Tuple

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class RetrievalService:
    """
    Retrieval service with semantic search and metadata filtering.
    """
    
    def __init__(self, vector_db, embedding_service):
        """Initialize retrieval service."""
        self.vector_db = vector_db
        self.embedding_service = embedding_service
        self.top_k = settings.retrieval_top_k
        self.similarity_threshold = settings.similarity_threshold
        self.error_patterns = settings.error_patterns_list
        self.error_regexes = [re.compile(p, re.IGNORECASE) for p in self.error_patterns]
    
    async def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_document: Optional[str] = None,
        filter_page: Optional[int] = None,
        use_semantic: bool = True,
    ) -> List[Dict]:
        """
        Retrieve relevant chunks for query.
        
        Args:
            query: User query
            top_k: Number of results
            filter_document: Filter by document
            filter_page: Filter by page
            use_semantic: Use semantic search
            
        Returns:
            List of retrieved chunks with metadata
        """
        k = top_k or self.top_k
        
        logger.info(f"Retrieving {k} chunks for query: {query[:100]}")
        
        # Generate query embedding
        query_embedding = await self.embedding_service.generate_embedding(query)
        
        # Query vector store
        results = self.vector_db.query(
            query_embedding=query_embedding,
            n_results=k * 2,  # Get more for reranking
            filter_document=filter_document,
            filter_page=filter_page,
        )
        
        # Process results
        retrieved = self._process_results(results, query)
        
        # Filter by similarity
        retrieved = [
            r for r in retrieved 
            if r["similarity_score"] >= self.similarity_threshold
        ]
        
        # Take top k
        retrieved = retrieved[:k]
        
        logger.info(f"Retrieved {len(retrieved)} chunks")
        
        return retrieved
    
    def _process_results(self, results: Dict, query: str) -> List[Dict]:
        """
        Process vector store results.
        """
        retrieved = []
        
        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        
        for i, chunk_id in enumerate(ids):
            if i >= len(documents) or i >= len(metadatas):
                continue
            
            text = documents[i]
            meta = metadatas[i]
            
            # Convert distance to similarity
            similarity = 1.0 - distances[i] if i < len(distances) else 0.0
            
            # Extract error code from text
            error_code = self._extract_error_code(text)
            
            chunk = {
                "chunk_id": chunk_id,
                "text": text,
                "document_id": meta.get("document_id", ""),
                "document_name": meta.get("document_name", ""),
                "page_number": int(meta.get("page_number", 0)),
                "section_heading": meta.get("section_heading", ""),
                "chunk_index": int(meta.get("chunk_index", 0)),
                "extraction_source": meta.get("extraction_source", "text"),
                "similarity_score": similarity,
                "is_error_code": meta.get("is_error_code", "False") == "True",
                "error_code": error_code,
            }
            
            retrieved.append(chunk)
        
        # Sort by similarity
        retrieved.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        return retrieved
    
    def _extract_error_code(self, text: str) -> Optional[str]:
        """
        Extract error code from text.
        """
        for regex in self.error_regexes:
            match = regex.search(text)
            if match:
                return match.group(0)
        return None
    
    async def retrieve_error_codes(self, error_code: str) -> List[Dict]:
        """
        Retrieve chunks specifically for an error code.
        
        Args:
            error_code: Error code to search for
            
        Returns:
            List of retrieved chunks
        """
        logger.info(f"Retrieving chunks for error code: {error_code}")
        
        # Query with error code
        query_embedding = await self.embedding_service.generate_embedding(
            f"error code {error_code}"
        )
        
        results = self.vector_db.query(
            query_embedding=query_embedding,
            n_results=self.top_k * 2,
        )
        
        # Filter to error code chunks
        retrieved = self._process_results(results, error_code)
        
        # Further filter by error code presence
        filtered = [
            r for r in retrieved 
            if r.get("is_error_code") or r.get("error_code")
        ]
        
        if not filtered:
            # Fall back to all results
            filtered = retrieved
        
        return filtered[:self.top_k]
    
    async def retrieve_by_page(
        self,
        document_id: str,
        page_number: int,
    ) -> List[Dict]:
        """
        Retrieve all chunks from a specific page.
        
        Args:
            document_id: Document ID
            page_number: Page number
            
        Returns:
            List of chunks from page
        """
        results = self.vector_db.query(
            query_embedding=[0.0] * 384,  # Dummy embedding
            n_results=100,
            filter_document=document_id,
            filter_page=page_number,
        )
        
        return self._process_results(results, "")