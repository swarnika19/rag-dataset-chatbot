"""Streamlit chat interface for the RAG Dataset Chatbot.  Run:  streamlit run app.py"""
import pandas as pd
import streamlit as st

from src import config
from src.ui import render_sidebar

st.set_page_config(page_title="RAG Dataset Chatbot", page_icon="🎓", layout="wide")
s = render_sidebar()

st.title("🎓 RAG Dataset Chatbot")
st.caption("Answers come **only** from the loaded dataset. If the dataset doesn't contain the answer, "
           f"the bot replies: *“{config.FALLBACK}”*")

if "messages" not in st.session_state:
    st.session_state.messages = []
if st.sidebar.button("🗑️ Clear chat", use_container_width=True):
    st.session_state.messages = []
    st.rerun()


def show_sources(msg):
    sources, candidates = msg.get("sources") or [], msg.get("candidates") or []
    rows = sources if sources else candidates
    if not rows:
        return
    title = "📚 Sources used for this answer" if sources else "🔍 Closest records (rejected: not relevant enough)"
    with st.expander(title):
        table = pd.DataFrame([{
            "Record": f"[Record {i}]" if sources else "-",
            "Dataset id": r["record_id"],
            "Similarity": round(r["score"], 3),
            "Question": r.get("question") or "-",
            "Answer / text": r["answer"],
        } for i, r in enumerate(rows, start=1)])
        st.dataframe(table, hide_index=True, use_container_width=True)
        if msg.get("reason"):
            st.caption(msg["reason"])


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and s["show_sources"]:
            show_sources(msg)

prompt = st.chat_input("Ask a question about the dataset…")

if not st.session_state.messages and not prompt:
    st.markdown("#### Try one of these")
    examples = (["What courses are available?", "Does the institution help students find jobs?",
                 "What is the admission eligibility for Computer Science?", "What is the hostel fee?"]
                if s["is_builtin"] else [])
    cols = st.columns(max(1, len(examples)))
    for col, ex in zip(cols, examples):
        if col.button(ex, use_container_width=True):
            st.session_state.pending = ex
            st.rerun()

prompt = prompt or st.session_state.pop("pending", None)

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Searching the dataset and generating a grounded answer…"):
            result = s["bot"].ask(prompt, s["top_k"], s["threshold"])
        if result["status"] == "error":
            st.error(result["answer"])
        else:
            st.markdown(result["answer"])
        msg = {"role": "assistant", "content": result["answer"], "sources": result["sources"],
               "candidates": result["candidates"], "reason": result["reason"]}
        if s["show_sources"]:
            show_sources(msg)
    st.session_state.messages.append(msg)
