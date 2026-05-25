"""
Configuration Module
====================

Loads and manages application configuration from environment variables.
"""

import os
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # =========================================================================
    # LLM Configuration
    # =========================================================================
    llm_provider: str = Field(
        default="ollama",
        description="LLM provider: 'ollama' or 'openai'"
    )
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama API base URL"
    )
    ollama_model: str = Field(
        default="llama3.2",
        description="Ollama model name"
    )
    ollama_temperature: float = Field(
        default=0.1,
        description="Ollama temperature"
    )
    ollama_num_ctx: int = Field(
        default=8192,
        description="Ollama context window"
    )
    ollama_timeout: int = Field(
        default=300,
        description="Ollama request timeout in seconds"
    )
    
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key"
    )
    openai_model: str = Field(
        default="gpt-4o-mini",
        description="OpenAI model name"
    )
    openai_temperature: float = Field(
        default=0.1,
        description="OpenAI temperature"
    )
    openai_max_tokens: int = Field(
        default=4096,
        description="OpenAI max tokens"
    )
    
    # =========================================================================
    # Embedding Configuration
    # =========================================================================
    embedding_provider: str = Field(
        default="ollama",
        description="Embedding provider: 'ollama' or 'openai'"
    )
    embedding_model: str = Field(
        default="nomic-embed-text",
        description="Embedding model name"
    )
    embedding_model_openai: str = Field(
        default="text-embedding-3-small",
        description="OpenAI embedding model"
    )
    
    # =========================================================================
    # Vector Database Configuration
    # =========================================================================
    chroma_persist_directory: str = Field(
        default="/data/chroma_db",
        description="ChromaDB persist directory"
    )
    
    # =========================================================================
    # PDF Extraction Configuration
    # =========================================================================
    pdf_extraction_strategy: str = Field(
        default="hybrid",
        description="PDF extraction strategy: 'hybrid', 'pymupdf', 'pdfplumber', or 'ocr'"
    )
    enable_table_extraction: bool = Field(
        default=True,
        description="Enable table extraction"
    )
    enable_screenshot_extraction: bool = Field(
        default=True,
        description="Enable screenshot extraction"
    )
    enable_ocr_fallback: bool = Field(
        default=True,
        description="Enable OCR fallback for scanned PDFs"
    )
    
    # =========================================================================
    # Screenshot Settings
    # =========================================================================
    screenshot_dpi: int = Field(
        default=150,
        description="Screenshot DPI"
    )
    screenshot_format: str = Field(
        default="png",
        description="Screenshot format: 'png' or 'jpg'"
    )
    screenshot_quality: int = Field(
        default=95,
        description="Screenshot quality (1-100)"
    )
    
    # =========================================================================
    # OCR Settings
    # =========================================================================
    ocr_engine: str = Field(
        default="tesseract",
        description="OCR engine: 'tesseract'"
    )
    ocr_lang: str = Field(
        default="eng",
        description="OCR language"
    )
    ocr_dpi: int = Field(
        default=300,
        description="OCR DPI"
    )
    
    # =========================================================================
    # Chunking Configuration
    # =========================================================================
    chunk_size: int = Field(
        default=1500,
        description="Chunk size in characters"
    )
    chunk_overlap: int = Field(
        default=200,
        description="Chunk overlap in characters"
    )
    min_chunk_length: int = Field(
        default=100,
        description="Minimum chunk length"
    )
    section_aware_chunking: bool = Field(
        default=True,
        description="Enable section-aware chunking"
    )
    
    # =========================================================================
    # Retrieval Configuration
    # =========================================================================
    retrieval_top_k: int = Field(
        default=10,
        description="Number of top results to retrieve"
    )
    rerank_results: bool = Field(
        default=False,
        description="Enable result reranking"
    )
    similarity_threshold: float = Field(
        default=0.3,
        description="Similarity threshold for retrieval"
    )
    
    # =========================================================================
    # Error Code Detection
    # =========================================================================
    error_code_patterns: str = Field(
        default="ERROR,ERR,E\\d{3},FAULT,CODE,\\b\d{2}\b",
        description="Error code regex patterns (comma-separated)"
    )
    warning_code_patterns: str = Field(
        default="WARN,WARNING,\bW\d{3}\b",
        description="Warning code regex patterns"
    )
    warning_level_patterns: str = Field(
        default="DANGER,CAUTION,IMPORTANT",
        description="Warning level patterns"
    )
    
    # =========================================================================
    # Application Configuration
    # =========================================================================
    api_host: str = Field(
        default="0.0.0.0",
        description="API host"
    )
    api_port: int = Field(
        default=8000,
        description="API port"
    )
    cors_origins: str = Field(
        default="*",
        description="CORS origins"
    )
    
    upload_dir: str = Field(
        default="/data/uploads",
        description="Upload directory"
    )
    max_upload_size: int = Field(
        default=500,
        description="Max upload size in MB"
    )
    
    log_level: str = Field(
        default="INFO",
        description="Log level"
    )
    log_format: str = Field(
        default="json",
        description="Log format: 'json' or 'console'"
    )
    log_file: str = Field(
        default="/data/logs/app.log",
        description="Log file path"
    )
    
    # =========================================================================
    # Frontend Configuration
    # =========================================================================
    frontend_theme: str = Field(
        default="light",
        description="Frontend theme"
    )
    show_debug_info: bool = Field(
        default=False,
        description="Show debug info"
    )
    enable_chat_history: bool = Field(
        default=True,
        description="Enable chat history"
    )
    max_chat_history: int = Field(
        default=50,
        description="Max chat history items"
    )
    
    @property
    def error_patterns_list(self) -> List[str]:
        """Convert error code patterns string to list."""
        return [p.strip() for p in self.error_code_patterns.split(",")]
    
    @property
    def warning_patterns_list(self) -> List[str]:
        """Convert warning code patterns string to list."""
        return [p.strip() for p in self.warning_code_patterns.split(",")]
    
    @property
    def warning_level_list(self) -> List[str]:
        """Convert warning level patterns string to list."""
        return [p.strip() for p in self.warning_level_patterns.split(",")]
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Convert CORS origins string to list."""
        if self.cors_origins == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    """
    return Settings()


# Global settings instance
settings = get_settings()