"""
Logging Configuration
=====================

Configures structured logging for the application.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from loguru import logger

from app.config import settings


class JsonFormatter:
    """
    JSON log formatter for production logging.
    """
    
    def __call__(self, record: Dict[str, Any]) -> str:
        """
        Format log record as JSON.
        """
        import json
        import uuid
        
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record["level"].name,
            "logger": record["name"],
            "message": record["message"],
            "module": record["module"],
            "function": record["function"],
            "line": record["line"],
        }
        
        # Add exception info if present
        if record.get("exception"):
            log_data["exception"] = str(record["exception"])
        
        # Add extra fields
        for key, value in record.get("extra", {}).items():
            log_data[key] = value
        
        return json.dumps(log_data) + "\n"


def setup_logging() -> None:
    """
    Configure application logging.
    """
    # Remove default handler
    logger.remove()
    
    # Console handler with human-readable format
    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )
    
    logger.add(
        sys.stdout,
        format=console_format,
        level=settings.log_level,
        colorize=True,
        backtrace=True,
        diagnose=True,
    )
    
    # File handler
    log_dir = Path(settings.log_file).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    if settings.log_format == "json":
        # JSON format for production
        logger.add(
            settings.log_file,
            format=JsonFormatter(),
            level=settings.log_level,
            rotation="100 MB",
            retention="30 days",
            compression="gz",
            enqueue=True,
        )
    else:
        # Standard format
        file_format = (
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "{message}"
        )
        
        logger.add(
            settings.log_file,
            format=file_format,
            level=settings.log_level,
            rotation="100 MB",
            retention="30 days",
            compression="gz",
            enqueue=True,
        )
    
    # Set logger level
    logger.level = settings.log_level
    
    # Configure third-party loggers
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("fastapi").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)
    logging.getLogger("pdfplumber").setLevel(logging.WARNING)
    logging.getLogger("PyMuPDF").setLevel(logging.WARNING)


def get_logger(name: str = __name__):
    """
    Get a logger instance.
    """
    return logger.bind(name=name)