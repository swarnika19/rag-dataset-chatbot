"""Shared Streamlit helpers (sidebar + cached pipeline) used by every page."""
from __future__ import annotations

import io

import streamlit as st

from . import config
from .chatbot import RAGChatbot
from .llm import create_llm
from .pipeline import build_vector_store, load_and_prepare

PROVIDERS = {
    "Auto (Groq → Ollama → retrieval-only)": "auto",
    "Groq (free API key)": "groq",
    "Ollama (local, no key)": "ollama",
    "No LLM (retrieval only)": "none",
}


@st.cache_resource(show_spinner="Building the vector index (first run downloads the embedding model, ~90 MB)…")
def _cached_pipeline(file_bytes: bytes, filename: str, use_disk_cache: bool):
    df, report, docs = load_and_prepare(io.BytesIO(file_bytes), filename)
    store, from_cache = build_vector_store(docs, config.INDEX_DIR if use_disk_cache else None)
    return df, report, store, from_cache


@st.cache_resource(ttl=120, show_spinner=False)
def _cached_llm(provider: str, groq_key: str):
    return create_llm(provider, groq_key)


def render_sidebar():
    with st.sidebar:
        st.header("⚙️ Settings")
        source = st.radio("Dataset", ["Built-in College FAQ", "Upload my own CSV/JSON"], key="dataset_source")
        uploaded = None
        if source.startswith("Upload"):
            uploaded = st.file_uploader("CSV or JSON file", type=["csv", "json"], key="upload")
            st.caption("Works best with question/answer columns, but any text columns are supported.")

        label = st.selectbox("LLM provider", list(PROVIDERS), key="provider")
        provider = PROVIDERS[label]
        groq_key = config.GROQ_API_KEY
        if provider in ("auto", "groq") and not groq_key:
            groq_key = st.text_input("Groq API key (free)", type="password", key="groq_key",
                                     help="Free key from https://console.groq.com/keys. "
                                          "Kept only in this browser session. Put it in .env to avoid retyping.")
        top_k = st.slider("Top-k records to retrieve", 1, 10, config.TOP_K, key="top_k")
        threshold = st.slider("Similarity threshold", 0.0, 1.0, config.SIMILARITY_THRESHOLD, 0.01, key="threshold",
                              help="Records scoring below this are ignored. Higher = stricter.")
        show_sources = st.checkbox("Show retrieved sources & scores", True, key="show_sources")

    if uploaded is not None:
        file_bytes, filename, disk = uploaded.getvalue(), uploaded.name, False
    else:
        file_bytes, filename, disk = config.DATA_PATH.read_bytes(), config.DATA_PATH.name, True

    try:
        df, report, store, _ = _cached_pipeline(file_bytes, filename, disk)
    except Exception as exc:
        st.error(f"Could not load the dataset: {exc}")
        st.stop()

    llm, note = _cached_llm(provider, groq_key or "")
    with st.sidebar:
        st.divider()
        st.markdown(f"**Active LLM:** {llm.name}")
        if note:
            st.warning(note)
        with st.expander("📄 Dataset cleaning report"):
            st.write(f"File: `{filename}`")
            st.write(f"Rows in file: {report['original_rows']}")
            st.write(f"Empty rows removed: {report['empty_rows_removed']}")
            st.write(f"Rows without an answer removed: {report['missing_answer_removed']}")
            st.write(f"Duplicate rows removed: {report['duplicates_removed']}")
            st.write(f"Clean records: {report['final_rows']} → {report['documents']} searchable documents")

    bot = RAGChatbot(store, llm, top_k=top_k, threshold=threshold)
    return {"bot": bot, "df": df, "report": report, "filename": filename, "is_builtin": uploaded is None,
            "top_k": top_k, "threshold": threshold, "show_sources": show_sources, "llm": llm}
