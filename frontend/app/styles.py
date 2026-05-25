"""
Custom Styles

Apply custom CSS styles to Streamlit.
"""

import streamlit as st


def apply_styles():
    """Apply custom styles."""
    st.markdown("""
    <style>
    /* Main background */
    .stApp {
        background-color: #f8f9fa;
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #1a1a2e;
    }
    
    /* Cards */
    .stExpander {
        background-color: white;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Buttons */
    .stButton > button {
        border-radius: 8px;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #1a1a2e;
    }
    
    [data-testid="stSidebar"] .stRadio > label {
        color: white;
    }
    
    /* Text areas */
    .stTextArea textarea {
        border-radius: 8px;
    }
    
    /* Success/Warning/Error messages */
    .stSuccess {
        background-color: #d4edda;
        border-left: 4px solid #28a745;
    }
    
    .stWarning {
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
    }
    
    .stError {
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
    }
    
    /* Code blocks */
    code {
        background-color: #e9ecef;
        padding: 2px 6px;
        border-radius: 4px;
    }
    
    /* Images */
    .stImage img {
        border-radius: 8px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    /* Divider */
    hr {
        margin: 20px 0;
    }
    
    /* Custom container */
    .custom-container {
        padding: 20px;
        background-color: white;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 10px 0;
    }
    </style>
    
    <style>
    /* Dark mode adjustments */
    @media (prefers-color-scheme: dark) {
        .stApp {
            background-color: #0e1117;
        }
        
        h1, h2, h3 {
            color: #ffffff;
        }
    }
    </style>
    """, unsafe_allow_html=True)