"""
Service Manual RAG Page

Main page component for Streamlit multi-page app.
"""

import sys
from pathlib import Path

# Add app directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import main

if __name__ == "__main__":
    main()