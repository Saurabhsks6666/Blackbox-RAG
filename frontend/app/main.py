"""
Industrial Service Manual RAG - Frontend

Streamlit application for querying service manuals.
"""

import os
import base64
from io import BytesIO
from pathlib import Path
from typing import List, Optional

import httpx
import streamlit as st
from PIL import Image

from app.styles import apply_styles

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# Apply custom styles
apply_styles()

# Page configuration
st.set_page_config(
    page_title="Industrial Service Manual RAG",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)


class APIClient:
    """API client for backend communication."""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.client = httpx.Client(timeout=120.0)
    
    def get(self, endpoint: str) -> dict:
        """GET request."""
        response = self.client.get(f"{self.base_url}{endpoint}")
        response.raise_for_status()
        return response.json()
    
    def post(self, endpoint: str, data: dict) -> dict:
        """POST request."""
        response = self.client.post(
            f"{self.base_url}{endpoint}",
            json=data,
        )
        response.raise_for_status()
        return response.json()
    
    def close(self):
        """Close client."""
        self.client.close()


def init_session_state():
    """Initialize session state."""
    if "api_client" not in st.session_state:
        st.session_state.api_client = APIClient(API_BASE_URL)
    
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    if "sidebar_tab" not in st.session_state:
        st.session_state.sidebar_tab = "upload"


def show_sidebar():
    """Show sidebar with controls."""
    with st.sidebar:
        st.title("🔧 Service Manual RAG")
        
        # Navigation
        st.session_state.sidebar_tab = st.radio(
            "Navigation",
            ["Upload", "Documents", "Settings", "Help"],
        )
        
        st.divider()
        
        if st.session_state.sidebar_tab == "Upload":
            show_upload_tab()
        elif st.session_state.sidebar_tab == "Documents":
            show_documents_tab()
        elif st.session_state.sidebar_tab == "Settings":
            show_settings_tab()
        elif st.session_state.sidebar_tab == "Help":
            show_help_tab()


def show_upload_tab():
    """Show upload tab."""
    st.header("📤 Upload Service Manual")
    
    st.info("Upload PDF files to add them to the knowledge base.")
    
    uploaded_file = st.file_uploader(
        "Choose PDF file",
        type=["pdf"],
        help="Upload service manual PDFs",
    )
    
    if uploaded_file:
        st.success(f"Selected: {uploaded_file.name}")
        
        if st.button("Process Document", type="primary"):
            with st.spinner("Processing document..."):
                try:
                    api = st.session_state.api_client
                    
                    # Upload and process
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                    response = api.client.post(
                        f"{API_BASE_URL}/api/documents/upload",
                        files=files,
                    )
                    
                    st.success(f"Document processed: {response.get('message', 'Success')}")
                    
                except Exception as e:
                    st.error(f"Processing failed: {str(e)}")


def show_documents_tab():
    """Show documents tab."""
    st.header("📚 Document Library")
    
    try:
        api = st.session_state.api_client
        documents = api.get("/api/documents")
        
        doc_list = documents.get("documents", [])
        
        if not doc_list:
            st.info("No documents uploaded yet.")
            return
        
        for doc in doc_list:
            with st.expander(f"{doc.get('name', 'Unknown')}"):
                st.write(f"**ID:** {doc.get('id', '')}")
                st.write(f"**Chunks:** {doc.get('chunk_count', 0)}")
                st.write(f"**Pages:** {doc.get('page_count', 0)}")
                
                if st.button("Delete", key=f"delete_{doc.get('id')}"):
                    try:
                        api.client.delete(f"/api/documents/{doc.get('id')}")
                        st.success("Document deleted")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Delete failed: {str(e)}")
        
    except Exception as e:
        st.error(f"Failed to load documents: {str(e)}")


def show_settings_tab():
    """Show settings tab."""
    st.header("⚙️ Settings")
    
    st.subheader("LLM Configuration")
    
    llm_provider = st.selectbox(
        "LLM Provider",
        ["ollama", "openai"],
        index=0,
    )
    
    model_name = st.text_input("Model Name", value="llama3.2")
    
    st.subheader("Indexing")
    
    if st.button("Rebuild Index"):
        try:
            api = st.session_state.api_client
            api.post("/api/rebuild-index", {})
            st.success("Index rebuilt")
        except Exception as e:
            st.error(f"Rebuild failed: {str(e)}")
    
    if st.button("Clear Database", type="primary"):
        try:
            api = st.session_state.api_client
            api.post("/api/clear-database", {})
            st.success("Database cleared")
            st.rerun()
        except Exception as e:
            st.error(f"Clear failed: {str(e)}")


def show_help_tab():
    """Show help tab."""
    st.header("❓ Help")
    
    st.markdown("""
    ## How to Use
    
    1. **Upload** service manual PDFs using the Upload tab
    2. **Wait** for the document to be processed
    3. **Ask** technical questions in the chat
    
    ## Example Questions
    
    - "What is error code 13?"
    - "Error 41 solution"
    - "Height sensor troubleshooting"
    - "Battery harness diagram"
    - "Wiring for lidar controller"
    - "Hydraulic pump issue"
    - "CAN communication fault"
    - "Fork height calibration"
    
    ## Features
    
    - Multi-layer PDF extraction
    - OCR for scanned PDFs
    - Table extraction
    - Screenshot extraction
    - Two-stage answer generation
    """)


def show_screenshot(image_path: str, caption: str = "") -> Optional[Image.Image]:
    """Load and display screenshot."""
    if not image_path:
        return None
    
    try:
        if Path(image_path).exists():
            img = Image.open(image_path)
            return img
    except Exception:
        pass
    
    return None


def display_screenshot_viewer(screenshot_path: str, document_name: str, page_number: int):
    """Display interactive screenshot viewer."""
    if not screenshot_path or not Path(screenshot_path).exists():
        st.warning(f"No screenshot available for page {page_number}")
        return
    
    try:
        img = Image.open(screenshot_path)
        
        # Display with options
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.image(
                img,
                caption=f"{document_name} - Page {page_number}",
                use_container_width=True,
            )
        
        with col2:
            st.write("**Page Info**")
            st.write(f"Document: {document_name}")
            st.write(f"Page: {page_number}")
            
            # Download button
            with open(screenshot_path, "rb") as f:
                st.download_button(
                    "Download Image",
                    f,
                    f"page_{page_number}.png",
                    "image/png",
                )
                
    except Exception as e:
        st.warning(f"Could not load screenshot: {str(e)}")


def show_chat_interface():
    """Show main chat interface."""
    st.title("🔧 Industrial Service Manual RAG")
    
    st.markdown("Ask technical questions about service manuals")
    
    # Query input
    query = st.text_area(
        "Your Question",
        placeholder="e.g., What is error code 13? Height sensor troubleshooting...",
        height=100,
    )
    
    # Query options
    col1, col2 = st.columns([1, 1])
    
    with col1:
        top_k = st.slider("Number of results", 3, 20, 10)
    
    with col2:
        show_screenshots = st.checkbox("Show screenshots", value=True)
    
    # Submit button
    if query and st.button("Get Answer", type="primary"):
        with st.spinner("Processing query..."):
            try:
                api = st.session_state.api_client
                
                # Send query
                response = api.client.post(
                    f"{API_BASE_URL}/api/query",
                    params={
                        "query": query,
                        "top_k": top_k,
                        "include_screenshots": show_screenshots,
                    },
                )
                
                # Display results
                display_query_response(response)
                
                # Add to history
                st.session_state.chat_history.append({
                    "query": query,
                    "response": response,
                })
                
            except Exception as e:
                st.error(f"Query failed: {str(e)}")
    
    # Chat history
    if st.session_state.chat_history:
        st.divider()
        st.subheader("Recent Queries")
        
        for i, item in enumerate(reversed(st.session_state.chat_history[-5:])):
            with st.expander(f"Q: {item['query'][:50]}..."):
                response = item["response"]
                display_query_response(response, expanded=False)


def display_query_response(response: dict, expanded: bool = True):
    """Display query response with all components."""
    
    # Direct PDF Answer
    direct = response.get("direct_pdf_answer", {})
    
    if direct.get("found"):
        st.success("✓ Found in PDF")
        
        with st.container():
            st.subheader("📄 Direct PDF Answer")
            
            if direct.get("error_code"):
                st.markdown(f"**Error Code:** `{direct.get('error_code')}`")
            
            if direct.get("answer"):
                st.markdown(direct.get("answer"))
            
            if direct.get("issue_description"):
                st.markdown(f"**Issue:** {direct.get('issue_description')}")
            
            causes = direct.get("causes", [])
            if causes:
                st.markdown("**Possible Causes:**")
                for cause in causes:
                    st.markdown(f"- {cause}")
            
            actions = direct.get("corrective_actions", [])
            if actions:
                st.markdown("**Corrective Actions:**")
                for action in actions:
                    st.markdown(f"- {action}")
            
            steps = direct.get("troubleshooting_steps", [])
            if steps:
                st.markdown("**Troubleshooting Steps:**")
                for step in steps:
                    st.markdown(f"- {step}")
            
            # Source
            source = direct.get("source", {})
            if source:
                st.markdown("---")
                st.caption(f"Source: {source.get('document_name', '')} - Page {source.get('page_number', 0)}")
                
                # Show screenshot
                if show_screenshots and source.get("screenshot_path"):
                    display_screenshot_viewer(
                        source.get("screenshot_path"),
                        source.get("document_name", ""),
                        source.get("page_number", 0),
                    )
    else:
        st.warning("⚠ Information not found in PDF")
        
        if direct.get("not_found_message"):
            st.markdown(direct.get("not_found_message"))
    
    # AI Answer
    ai = response.get("ai_answer", {})
    
    if ai.get("answer"):
        st.divider()
        st.subheader("🤖 AI Explanation")
        
        if ai.get("is_ai_generated"):
            st.caption("AI-generated answer")
        
        if ai.get("disclaimer"):
            st.warning(ai.get("disclaimer"))
        
        st.markdown(ai.get("answer"))
    
    # Sources
    sources = response.get("sources", [])
    
    if sources:
        st.divider()
        st.subheader("📚 Source References")
        
        for i, source in enumerate(sources[:5]):
            with st.expander(f"Source {i+1}: {source.get('document_name', '')} - Page {source.get('page_number', 0)}"):
                st.markdown(f"**Document:** {source.get('document_name', '')}")
                st.markdown(f"**Page:** {source.get('page_number', 0)}")
                st.markdown(f"**Similarity:** {source.get('similarity_score', 0):.2f}")
                st.markdown(f"_{source.get('text', '')}_")
                
                if show_screenshots and source.get("screenshot_path"):
                    display_screenshot_viewer(
                        source.get("screenshot_path"),
                        source.get("document_name", ""),
                        source.get("page_number", 0),
                    )


def main():
    """Main application."""
    init_session_state()
    
    show_sidebar()
    show_chat_interface()


if __name__ == "__main__":
    main()