"""Evaluation page: runs the test questions and shows retrieval / grounding accuracy."""
import pandas as pd
import streamlit as st

from src import config
from src.evaluation import load_tests, run_evaluation, summarise, to_markdown
from src.ui import render_sidebar

st.set_page_config(page_title="Evaluation · RAG Chatbot", page_icon="📊", layout="wide")
s = render_sidebar()

st.title("📊 Evaluation")
st.caption("Runs the questions in `tests/test_questions.json` (factual, paraphrased and out-of-dataset) "
           "against the current settings and checks retrieval accuracy and grounding.")

if not s["is_builtin"]:
    st.warning("The test questions are written for the built-in College FAQ dataset. "
               "Switch the dataset back in the sidebar to get meaningful results.")

tests = load_tests()
st.write(f"{len(tests)} test questions · LLM: **{s['llm'].name}** · top-k {s['top_k']} · threshold {s['threshold']}")

if st.button("▶️ Run evaluation", type="primary"):
    bar = st.progress(0.0, text="Running tests…")
    delay = 1.0 if s["llm"].name.startswith("Groq") else 0.0  # stay inside free-tier rate limits
    rows = run_evaluation(s["bot"], tests, s["top_k"], s["threshold"], delay=delay,
                          progress=lambda i, n: bar.progress(i / n, text=f"Test {i}/{n}"))
    bar.empty()
    st.session_state.eval_rows = rows

rows = st.session_state.get("eval_rows")
if rows:
    summ = summarise(rows)
    c = st.columns(4)
    c[0].metric("Tests passed", f"{summ['passed']}/{summ['total']}", f"{summ['pass_rate']}%")
    c[1].metric("Retrieval accuracy", f"{summ['retrieval_accuracy']}%")
    c[2].metric("Answerable → grounded answer", f"{summ['answer_accuracy']}%")
    c[3].metric("Out-of-dataset → fallback", f"{summ['fallback_accuracy']}%")

    st.dataframe(pd.DataFrame([{
        "#": r["id"], "Type": r["type"], "Question": r["question"], "Expected": r["expected"],
        "Actual": r["actual"], "Retrieved ids": ", ".join(r["retrieved_ids"]), "Top score": r["top_score"],
        "Grounded": "Yes" if r["grounded"] else "No", "Status": "✅ Pass" if r["passed"] else "❌ Fail",
    } for r in rows]), hide_index=True, use_container_width=True)

    md = to_markdown(rows, {"dataset": s["filename"], "llm": s["llm"].name,
                            "top_k": s["top_k"], "threshold": s["threshold"]})
    st.download_button("⬇️ Download test_report.md", md, file_name="test_report.md", mime="text/markdown")
