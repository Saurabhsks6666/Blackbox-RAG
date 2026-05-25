FROM python:3.11-slim

# ============================================================================
# Set environment variables
# ============================================================================
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive

# ============================================================================
# Install system dependencies
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    wget \
    tesseract-ocr \
    tesseract-ocr-eng \
    leptonica-dev \
    libpoppler-cpp-dev \
    libpoppler-utils \
    poppler-utils \
    fonts-dejavu-core \
    fonts-liberation \
    libicu-dev \
    libxml2-dev \
    libxslt1-dev \
    zlib1g-dev \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# ============================================================================
# Create app directory
# ============================================================================
WORKDIR /app

# ============================================================================
# Copy requirements first for better caching
# ============================================================================
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ============================================================================
# Copy application code
# ============================================================================
COPY app/ ./app/

# ============================================================================
# Create data directories
# ============================================================================
RUN mkdir -p /data/uploads /data/chroma_db /data/logs /data/screenshots

# ============================================================================
# Expose port
# ============================================================================
EXPOSE 8000

# ============================================================================
# Health check
# ============================================================================
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ============================================================================
# Run application
# ============================================================================
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]