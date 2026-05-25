# Industrial Service Manual RAG

Production-ready RAG application for industrial service manuals with multi-layer PDF extraction, OCR fallback, and two-stage answer generation.

## Features

- **Multi-layer PDF Extraction**: PyMuPDF, pdfplumber, and OCR fallback
- **Table Extraction**: Automatic detection of error code tables, diagnostic tables
- **Screenshot Extraction**: High-quality page screenshots for diagrams
- **Two-stage Answers**: Direct PDF answer + AI explanation
- **Error Code Detection**: Automatic detection and matching
- **Docker Deployment**: Production-ready containers
- **Modular Architecture**: Clean, scalable design

## Quick Start

```bash
# Clone and navigate to project
cd industrial-rag

# Start services
docker-compose up --build

# Access application
# Frontend: http://localhost:8501
# API: http://localhost:8000