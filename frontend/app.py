import streamlit as st
import requests
import os
from datetime import datetime

# ── Config ───────────────────────────────────────────────────────────────────

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="TailorTalk — Drive Assistant",
    page_icon="🗂️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=Space+Grotesk:wght@400;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Hide default Streamlit header */
#MainMenu, header, footer { visibility: hidden; }

/* App background */
.stApp {
    background: #0f0f13;
    color: #e8e8f0;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #16161f !important;
    border-right: 1px solid #2a2a3a;
}

section[data-testid="stSidebar"] * {
    color: #c8c8d8 !important;
}

/* Chat messages */
.stChatMessage {
    background: transparent !important;
    border: none !important;
}

[data-testid="stChatMessageContent"] {
    background: #1e1e2e !important;
    border: 1px solid #2a2a3a !important;
    border-radius: 12px !important;
    color: #e8e8f0 !important;
}

/* User messages */
[data-testid="stChatMessageContent"][class*="user"] {
    background: #1a1a3e !important;
    border-color: #3a3a6a !important;
}

/* Chat input */
.stChatInput textarea {
    background: #1e1e2e !important;
    border: 1px solid #3a3a5a !important;
    border-radius: 12px !important;
    color: #e8e8f0 !important;
    font-family: 'DM Sans', sans-serif !important;
}

.stChatInput textarea:focus {
    border-color: #6e6ef0 !important;
    box-shadow: 0 0 0 2px rgba(110, 110, 240, 0.2) !important;
}

/* File cards */
.file-card {
    background: #1e1e2e;
    border: 1px solid #2a2a3a;
    border-radius: 10px;
    padding: 12px 16px;
    margin: 6px 0;
    display: flex;
    align-items: center;
    gap: 12px;
    transition: border-color 0.2s;
}

.file-card:hover {
    border-color: #6e6ef0;
}

.file-icon {
    font-size: 1.4rem;
    min-width: 28px;
    text-align: center;
}

.file-info { flex: 1; }

.file-name {
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 600;
    font-size: 0.9rem;
    color: #e8e8f0;
    text-decoration: none;
}

.file-name:hover { color: #9090ff; }

.file-meta {
    font-size: 0.75rem;
    color: #7070a0;
    margin-top: 2px;
}

.file-badge {
    font-size: 0.65rem;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 20px;
    background: #2a2a4a;
    color: #9090d0;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* Header */
.tt-header {
    padding: 20px 0 10px 0;
    border-bottom: 1px solid #2a2a3a;
    margin-bottom: 20px;
}

.tt-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.6rem;
    font-weight: 700;
    color: #e8e8f0;
    margin: 0;
    letter-spacing: -0.5px;
}

.tt-subtitle {
    font-size: 0.85rem;
    color: #6060a0;
    margin: 4px 0 0 0;
}

.tt-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    background: #4caf88;
    border-radius: 50%;
    margin-right: 6px;
    animation: pulse 2s infinite;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}

/* Quick actions */
.quick-btn {
    background: #1e1e2e;
    border: 1px solid #2a2a3a;
    border-radius: 8px;
    padding: 8px 12px;
    color: #a0a0c8;
    font-size: 0.8rem;
    cursor: pointer;
    width: 100%;
    text-align: left;
    margin: 3px 0;
    transition: all 0.2s;
}

.quick-btn:hover {
    border-color: #6e6ef0;
    color: #c8c8f0;
    background: #22223a;
}

/* Spinner */
.stSpinner > div { border-color: #6e6ef0 transparent transparent transparent !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0f0f13; }
::-webkit-scrollbar-thumb { background: #2a2a3a; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

MIME_ICONS = {
    "application/pdf": "📄",
    "application/vnd.google-apps.document": "📝",
    "application/vnd.google-apps.spreadsheet": "📊",
    "application/vnd.google-apps.presentation": "📑",
    "image/png": "🖼️",
    "image/jpeg": "🖼️",
    "text/plain": "📃",
    "text/csv": "📋",
}

QUICK_PROMPTS = [
    ("📂", "Show all files", "List all files in the Drive folder"),
    ("📄", "Find PDFs", "Find all PDF files"),
    ("📊", "Find spreadsheets", "Find all Google Sheets and Excel files"),
    ("📝", "Find Google Docs", "Find all Google Docs"),
    ("🔍", "Search by content", "Find files containing the word 'report'"),
    ("🕐", "Recent files", "Show files modified in the last 7 days"),
]


def get_file_icon(mime: str) -> str:
    return MIME_ICONS.get(mime, "📁")


def format_date(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%b %d, %Y")
    except Exception:
        return iso_str[:10]


def render_file_card(f: dict):
    icon = get_file_icon(f.get("mimeType", ""))
    name = f.get("name", "Untitled")
    link = f.get("link", "#")
    ftype = f.get("type", "File")
    modified = format_date(f.get("modifiedTime", ""))

    st.markdown(f"""
    <div class="file-card">
        <div class="file-icon">{icon}</div>
        <div class="file-info">
            <a class="file-name" href="{link}" target="_blank">{name}</a>
            <div class="file-meta">{modified}</div>
        </div>
        <span class="file-badge">{ftype}</span>
    </div>
    """, unsafe_allow_html=True)


def call_backend(message: str, history: list) -> dict:
    """Call the FastAPI backend."""
    try:
        resp = requests.post(
            f"{BACKEND_URL}/chat",
            json={"message": message, "history": history},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError:
        return {
            "response": "⚠️ Cannot connect to the backend. Make sure the FastAPI server is running at " + BACKEND_URL,
            "files": [],
        }
    except Exception as e:
        return {"response": f"⚠️ Error: {str(e)}", "files": []}


# ── Session State ─────────────────────────────────────────────────────────────

if "messages" not in st.session_state:
    st.session_state.messages = []

if "all_files" not in st.session_state:
    st.session_state.all_files = []


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("""
    <div style="padding: 10px 0 20px 0;">
        <h2 style="font-family: 'Space Grotesk', sans-serif; font-size: 1.2rem; 
                   color: #e8e8f0; margin: 0; letter-spacing: -0.3px;">
            🗂️ TailorTalk
        </h2>
        <p style="font-size: 0.75rem; color: #5050a0; margin: 4px 0 0 0;">
            Google Drive AI Assistant
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("**Quick Actions**")
    for emoji, label, prompt in QUICK_PROMPTS:
        if st.button(f"{emoji} {label}", key=f"quick_{label}", use_container_width=True):
            st.session_state["pending_prompt"] = prompt

    st.divider()

    st.markdown("**Backend URL**")
    new_url = st.text_input("", value=BACKEND_URL, label_visibility="collapsed")
    if new_url != BACKEND_URL:
        BACKEND_URL = new_url

    st.divider()

    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.all_files = []
        st.rerun()

    st.markdown("""
    <div style="margin-top: 20px; padding: 12px; background: #1a1a2a; 
                border-radius: 8px; border: 1px solid #2a2a3a;">
        <p style="font-size: 0.72rem; color: #5050a0; margin: 0; line-height: 1.6;">
            <strong style="color: #7070b0;">Try asking:</strong><br>
            "Find the budget spreadsheet"<br>
            "Show me all images"<br>
            "Files modified this month"<br>
            "Anything about Q3 report"
        </p>
    </div>
    """, unsafe_allow_html=True)


# ── Main Layout ───────────────────────────────────────────────────────────────

col_chat, col_files = st.columns([3, 2], gap="large")

with col_chat:
    st.markdown("""
    <div class="tt-header">
        <h1 class="tt-title">
            <span class="tt-dot"></span>Drive Assistant
        </h1>
        <p class="tt-subtitle">Ask me to find any file in your Google Drive</p>
    </div>
    """, unsafe_allow_html=True)

    # Render chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "🗂️"):
            st.markdown(msg["content"])

    # Welcome message if empty
    if not st.session_state.messages:
        with st.chat_message("assistant", avatar="🗂️"):
            st.markdown("""
            👋 Hi! I'm **TailorTalk**, your Google Drive assistant.
            
            I can help you **find, filter, and discover files** using natural language. Try asking:
            
            - *"Show me all PDF files"*
            - *"Find documents containing 'budget'"*
            - *"List files modified in the last week"*
            - *"Find the spreadsheet named 'Q3'"*
            
            What would you like to find today?
            """)

    # Handle quick action prompt injection
    pending = st.session_state.pop("pending_prompt", None)

    # Chat input
    user_input = st.chat_input("Ask me to find a file...") or pending

    if user_input:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user", avatar="🧑"):
            st.markdown(user_input)

        # Get response from backend
        with st.chat_message("assistant", avatar="🗂️"):
            with st.spinner("Searching Drive..."):
                history = st.session_state.messages[:-1]  # exclude current
                result = call_backend(user_input, history)

            response_text = result.get("response", "")
            files = result.get("files", [])

            st.markdown(response_text)

            # Store files for side panel
            if files:
                st.session_state.all_files = files

        st.session_state.messages.append({"role": "assistant", "content": response_text})
        st.rerun()


# ── File Results Panel ────────────────────────────────────────────────────────

with col_files:
    st.markdown("""
    <div class="tt-header">
        <h1 class="tt-title">📁 Results</h1>
        <p class="tt-subtitle">Files found in your Drive</p>
    </div>
    """, unsafe_allow_html=True)

    files = st.session_state.get("all_files", [])

    if not files:
        st.markdown("""
        <div style="text-align: center; padding: 60px 20px; color: #404060;">
            <div style="font-size: 3rem; margin-bottom: 12px;">🗂️</div>
            <p style="font-size: 0.9rem;">Files found will appear here</p>
            <p style="font-size: 0.78rem; color: #30305a;">Ask me to search for something!</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="margin-bottom: 12px; font-size: 0.8rem; color: #6060a0;">
            {len(files)} file{"s" if len(files) != 1 else ""} found
        </div>
        """, unsafe_allow_html=True)

        for f in files:
            render_file_card(f)

        if len(files) >= 20:
            st.markdown("""
            <p style="font-size: 0.75rem; color: #5050a0; text-align: center; margin-top: 12px;">
                Showing top 20 results. Refine your search for more specific results.
            </p>
            """, unsafe_allow_html=True)
