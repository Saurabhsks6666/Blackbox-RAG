"""
LLM Service

Ollama and OpenAI LLM integration.
"""

import logging
from typing import Dict, List, Optional

import httpx

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class LLMService:
    """
    LLM service supporting Ollama and OpenAI.
    """
    
    def __init__(self):
        """Initialize LLM service."""
        self.llm_provider = settings.llm_provider
        self.ollama_base_url = settings.ollama_base_url
        self.ollama_model = settings.ollama_model
        self.ollama_temperature = settings.ollama_temperature
        self.ollama_num_ctx = settings.ollama_num_ctx
        self.ollama_timeout = settings.ollama_timeout
        
        self.openai_api_key = settings.openai_api_key
        self.openai_model = settings.openai_model
        self.openai_temperature = settings.openai_temperature
        self.openai_max_tokens = settings.openai_max_tokens
        
        self._client = None
    
    @property
    def client(self) -> httpx.AsyncClient:
        """Get async HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=float(self.ollama_timeout)
            )
        return self._client
    
    async def generate_answer(
        self,
        query: str,
        context: str,
        pdf_found: bool,
    ) -> str:
        """
        Generate answer using LLM.
        
        Args:
            query: User query
            context: Context from retrieved chunks
            pdf_found: Whether PDF information was found
            
        Returns:
            Generated answer
        """
        logger.info(f"Generating answer with {self.llm_provider}")
        
        if self.llm_provider == "ollama":
            return await self._generate_ollama_answer(query, context, pdf_found)
        else:
            return await self._generate_openai_answer(query, context, pdf_found)
    
    async def _generate_ollama_answer(
        self,
        query: str,
        context: str,
        pdf_found: bool,
    ) -> str:
        """Generate answer using Ollama."""
        prompt = self._build_prompt(query, context, pdf_found)
        
        try:
            response = await self.client.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "temperature": self.ollama_temperature,
                    "num_ctx": self.ollama_num_ctx,
                    "stream": False,
                },
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "").strip()
            
        except Exception as e:
            logger.error(f"Ollama generation failed: {str(e)}")
            return self._fallback_answer(query, pdf_found)
    
    async def _generate_openai_answer(
        self,
        query: str,
        context: str,
        pdf_found: bool,
    ) -> str:
        """Generate answer using OpenAI."""
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=self.openai_api_key)
            
            prompt = self._build_prompt(query, context, pdf_found)
            
            response = await client.chat.completions.create(
                model=self.openai_model,
                messages=[
                    {"role": "system", "content": "You are a technical support assistant for industrial equipment service manuals."},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.openai_temperature,
                max_tokens=self.openai_max_tokens,
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI generation failed: {str(e)}")
            return self._fallback_answer(query, pdf_found)
    
    def _build_prompt(
        self,
        query: str,
        context: str,
        pdf_found: bool,
    ) -> str:
        """Build prompt for LLM."""
        if pdf_found:
            base_instruction = (
                "You are a technical support assistant. "
                "Use the provided context from the service manual to answer the question. "
                "Be concise and accurate. "
                "If the answer is not in the context, say so clearly."
            )
        else:
            base_instruction = (
                "You are a technical support assistant. "
                "The specific information was not found in the uploaded manual. "
                "Provide a general technical explanation based on your knowledge. "
                "Clearly state that this is general guidance, not manual-specific."
            )
        
        prompt = f"""{base_instruction}

Context from service manual:
---
{context}
---

Question: {query}

Answer:"""
        
        return prompt
    
    def _fallback_answer(self, query: str, pdf_found: bool) -> str:
        """Fallback answer when LLM fails."""
        if pdf_found:
            return (
                "I found relevant information in the manual, "
                "but couldn't generate a detailed explanation. "
                "Please refer to the source citations for the full information."
            )
        else:
            return (
                "I couldn't find the specific information in the uploaded manual "
                "and the AI service is currently unavailable. "
                "Please try again later or consult the manual directly."
            )
    
    async def check_health(self) -> bool:
        """Check if LLM service is available."""
        try:
            if self.llm_provider == "ollama":
                response = await self.client.get(
                    f"{self.ollama_base_url}/api/tags"
                )
                return response.status_code == 200
            else:
                from openai import AsyncOpenAI
                client = AsyncOpenAI(api_key=self.openai_api_key)
                await client.models.list()
                return True
        except Exception as e:
            logger.warning(f"LLM health check failed: {str(e)}")
            return False
    
    async def close(self):
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None