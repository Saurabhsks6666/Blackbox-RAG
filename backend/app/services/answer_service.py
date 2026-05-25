"""
Answer Generation Service

Two-stage answer generation: Direct PDF + AI generated.
"""

import logging
import re
from typing import Dict, List, Optional

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class AnswerService:
    """
    Answer generation service with two-stage response.
    
    Stage 1: Direct PDF answer (strict, no hallucination)
    Stage 2: AI-generated explanation
    """
    
    def __init__(self, llm_service):
        """Initialize answer service."""
        self.llm_service = llm_service
        self.error_patterns = settings.error_patterns_list
        self.warning_patterns = settings.warning_patterns_list
        self.warning_levels = settings.warning_level_list
        
        # Compile patterns
        self.error_regexes = [
            re.compile(p, re.IGNORECASE) 
            for p in self.error_patterns
        ]
    
    async def generate_answer(
        self,
        query: str,
        retrieved_chunks: List[Dict],
        screenshots_dir: str,
    ) -> Dict:
        """
        Generate two-stage answer.
        """
        logger.info(f"Generating answer for query: {query[:100]}")
        
        # Stage 1: Direct PDF Answer
        direct_answer = self._generate_direct_pdf_answer(
            query,
            retrieved_chunks,
        )
        
        # Stage 2: AI Generated Answer
        ai_answer = await self._generate_ai_answer(
            query,
            retrieved_chunks,
            direct_answer.get("found", False),
        )
        
        # Build source citations
        sources = self._build_source_citations(
            retrieved_chunks,
            screenshots_dir,
        )
        
        return {
            "direct_pdf_answer": direct_answer,
            "ai_answer": ai_answer,
            "sources": sources,
        }
    
    def _generate_direct_pdf_answer(
        self,
        query: str,
        chunks: List[Dict],
    ) -> Dict:
        """
        Generate direct PDF answer (strict, no hallucination).
        """
        logger.info("Generating direct PDF answer")
        
        # Extract error code from query
        query_error_code = self._extract_error_code_from_query(query)
        
        # Find matching chunks
        matching_chunks = self._find_matching_chunks(
            query,
            chunks,
            query_error_code,
        )
        
        if not matching_chunks and query_error_code:
            matching_chunks = [
                c for c in chunks 
                if query_error_code.lower() in c.get("text", "").lower()
            ]
        
        if not matching_chunks:
            return {
                "found": False,
                "not_found_message": "This information was not found in the uploaded PDF.",
            }
        
        best_chunk = matching_chunks[0]
        text = best_chunk.get("text", "")
        
        # Extract structured information
        answer_data = self._extract_structured_info(text, query_error_code)
        
        return {
            "found": True,
            "answer": answer_data.get("summary", text[:500]),
            "error_code": query_error_code,
            "issue_description": answer_data.get("issue"),
            "causes": answer_data.get("causes", []),
            "corrective_actions": answer_data.get("actions", []),
            "troubleshooting_steps": answer_data.get("steps", []),
            "source": {
                "chunk_id": best_chunk.get("chunk_id", ""),
                "document_name": best_chunk.get("document_name", ""),
                "page_number": best_chunk.get("page_number", 0),
                "section": best_chunk.get("section_heading", ""),
                "text": text[:300],
                "screenshot_path": best_chunk.get("screenshot_path"),
                "similarity_score": best_chunk.get("similarity_score", 0),
            },
        }
    
    def _find_matching_chunks(
        self,
        query: str,
        chunks: List[Dict],
        error_code: Optional[str] = None,
    ) -> List[Dict]:
        """Find chunks matching the query."""
        matching = []
        
        query_lower = query.lower()
        
        for chunk in chunks:
            text_lower = chunk.get("text", "").lower()
            
            if error_code and error_code.lower() in text_lower:
                matching.append(chunk)
            elif any(keyword in text_lower for keyword in query_lower.split()):
                if chunk.get("similarity_score", 0) > 0.5:
                    matching.append(chunk)
        
        matching.sort(
            key=lambda x: x.get("similarity_score", 0), 
            reverse=True
        )
        
        return matching
    
    def _extract_error_code_from_query(self, query: str) -> Optional[str]:
        """Extract error code from query."""
        for regex in self.error_regexes:
            match = regex.search(query)
            if match:
                return match.group(0)
        return None
    
    def _extract_structured_info(
        self,
        text: str,
        error_code: Optional[str] = None,
    ) -> Dict:
        """Extract structured information from chunk text."""
        info = {
            "summary": text[:500],
            "issue": None,
            "causes": [],
            "actions": [],
            "steps": [],
        }
        
        lines = text.split("\n")
        
        in_causes = False
        in_actions = False
        in_steps = False
        
        for line in lines:
            line_lower = line.lower().strip()
            
            if any(kw in line_lower for kw in ["cause", "reason", "due to"]):
                in_causes = True
                in_actions = False
                in_steps = False
                continue
            elif any(kw in line_lower for kw in ["action", "corrective", "solution"]):
                in_causes = False
                in_actions = True
                in_steps = False
                continue
            elif any(kw in line_lower for kw in ["step", "procedure", "troubleshoot"]):
                in_causes = False
                in_actions = False
                in_steps = True
                continue
            
            line = line.strip()
            if not line or len(line) < 3:
                continue
            
            if in_causes and line.startswith(("-", "•", "*", "1.", "2.", "3.")):
                info["causes"].append(line.lstrip("- •*123. "))
            elif in_actions and line.startswith(("-", "•", "*", "1.", "2.", "3.")):
                info["actions"].append(line.lstrip("- •*123. "))
            elif in_steps and line.startswith(("-", "•", "*", "1.", "2.", "3.")):
                info["steps"].append(line.lstrip("- •*123. "))
        
        if not info["causes"]:
            info["causes"] = []
        if not info["actions"]:
            info["actions"] = []
        if not info["steps"]:
            info["steps"] = []
        
        return info
    
    async def _generate_ai_answer(
        self,
        query: str,
        chunks: List[Dict],
        pdf_found: bool,
    ) -> Dict:
        """Generate AI answer."""
        logger.info("Generating AI answer")
        
        if not chunks:
            return {
                "answer": "No relevant information found to generate an answer.",
                "is_ai_generated": True,
                "disclaimer": "Unable to generate answer without source material.",
                "based_on_pdf": False,
                "sources_used": [],
            }
        
        # Build context from chunks
        context = self._build_context(chunks)
        
        # Generate answer using LLM
        answer = await self.llm_service.generate_answer(
            query=query,
            context=context,
            pdf_found=pdf_found,
        )
        
        return {
            "answer": answer,
            "is_ai_generated": True,
            "disclaimer": "This answer is AI-generated and may need verification." 
                       if not pdf_found else None,
            "based_on_pdf": pdf_found,
            "sources_used": [
                {
                    "document_name": c.get("document_name", ""),
                    "page_number": c.get("page_number", 0),
                }
                for c in chunks[:3]
            ],
        }
    
    def _build_context(self, chunks: List[Dict]) -> str:
        """Build context from chunks."""
        context_parts = []
        
        for chunk in chunks[:5]:
            doc_name = chunk.get("document_name", "Unknown")
            page_num = chunk.get("page_number", 0)
            text = chunk.get("text", "")
            
            context_parts.append(
                f"Document: {doc_name}, Page {page_num}\n{text}\n"
            )
        
        return "\n\n".join(context_parts)
    
    def _build_source_citations(
        self,
        chunks: List[Dict],
        screenshots_dir: str,
    ) -> List[Dict]:
        """Build source citations."""
        citations = []
        
        for chunk in chunks[:10]:
            citations.append({
                "chunk_id": chunk.get("chunk_id", ""),
                "document_name": chunk.get("document_name", ""),
                "page_number": chunk.get("page_number", 0),
                "section": chunk.get("section_heading"),
                "text": chunk.get("text", "")[:200],
                "screenshot_path": chunk.get("screenshot_path"),
                "similarity_score": chunk.get("similarity_score", 0),
            })
        
        return citations