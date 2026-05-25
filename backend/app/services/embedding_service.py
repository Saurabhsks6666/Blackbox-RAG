"""
Embedding Service

Generate embeddings for document chunks.
"""

import logging
import uuid
from typing import Dict, List, Optional

import httpx

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class EmbeddingService:
    """
    Embedding service supporting Ollama and OpenAI.
    """
    
    def __init__(self):
        """Initialize embedding service."""
        self.embedding_provider = settings.embedding_provider
        self.ollama_base_url = settings.ollama_base_url
        self.ollama_model = settings.embedding_model
        self.openai_api_key = settings.openai_api_key
        self.openai_model = settings.embedding_model_openai
        
        self._client = None
    
    @property
    def client(self) -> httpx.AsyncClient:
        """Get async HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=120.0)
        return self._client
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        if self.embedding_provider == "ollama":
            return await self._generate_ollama_embedding(text)
        else:
            return await self._generate_openai_embedding(text)
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        logger.info(f"Generating embeddings for {len(texts)} texts")
        
        if self.embedding_provider == "ollama":
            embeddings = await self._generate_ollama_embeddings(texts)
        else:
            embeddings = await self._generate_openai_embeddings(texts)
        
        logger.info(f"Generated {len(embeddings)} embeddings")
        
        return embeddings
    
    async def _generate_ollama_embedding(self, text: str) -> List[float]:
        """
        Generate embedding using Ollama.
        """
        try:
            response = await self.client.post(
                f"{self.ollama_base_url}/api/embeddings",
                json={
                    "model": self.ollama_model,
                    "prompt": text,
                },
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("embedding", [])
            
        except Exception as e:
            logger.error(f"Ollama embedding failed: {str(e)}")
            raise
    
    async def _generate_ollama_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using Ollama (batch).
        """
        embeddings = []
        
        for i, text in enumerate(texts):
            try:
                embedding = await self._generate_ollama_embedding(text)
                embeddings.append(embedding)
                
                if (i + 1) % 10 == 0:
                    logger.debug(f"Embedded {i + 1}/{len(texts)}")
                    
            except Exception as e:
                logger.warning(f"Embedding failed for text {i}: {str(e)}")
                # Use zero vector as fallback
                embeddings.append([0.0] * 384)
        
        return embeddings
    
    async def _generate_openai_embedding(self, text: str) -> List[float]:
        """
        Generate embedding using OpenAI.
        """
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=self.openai_api_key)
            
            response = await client.embeddings.create(
                model=self.openai_model,
                input=text,
            )
            
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(f"OpenAI embedding failed: {str(e)}")
            raise
    
    async def _generate_openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using OpenAI (batch).
        """
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=self.openai_api_key)
            
            response = await client.embeddings.create(
                model=self.openai_model,
                input=texts,
            )
            
            # Sort by index to maintain order
            embeddings = sorted(
                response.data,
                key=lambda x: x.index
            )
            
            return [e.embedding for e in embeddings]
            
        except Exception as e:
            logger.error(f"OpenAI batch embedding failed: {str(e)}")
            raise
    
    async def close(self):
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None