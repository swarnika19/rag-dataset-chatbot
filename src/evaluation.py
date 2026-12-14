"""Step 10 - Automated test run that produces the test report."""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

from . import config


def load_tests(path=config.TESTS_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def evaluate_case(bot, case: dict, top_k: int, threshold: float) -> dict:
    res = bot.ask(case["question"], top_k, threshold)
    is_fallback = res["answer"] == config.FALLBACK
    retrieved = [c["record_id"] for c in res["candidates"] if c["score"] >= threshold]
    top_score = max((c["score"] for c in res["candidates"]), default=0.0)

    if case.get("expect_fallback"):
        retrieval_ok, grounded = None, is_fallback
        passed = is_fallback
    else:
        expected_ids = [str(x) for x in case.get("expected_ids", [])]
        retrieval_ok = any(r in expected_ids for r in retrieved) if expected_ids else None
        keywords = case.get("keywords", [])
        keyword_ok = any(k.lower() in res["answer"].lower() for k in keywords) if keywords else True
        grounded = res["status"] == "answered" and keyword_ok
        passed = grounded and retrieval_ok is not False

    return {**case, "actual": res["answer"], "status_detail": res["status"], "error": res["error"],
            "retrieved_ids": retrieved, "top_score": round(top_score, 3),
            "retrieval_ok": retrieval_ok, "grounded": grounded, "passed": passed}


def run_evaluation(bot, tests, top_k, threshold, delay: float = 0.0, progress=None):
    rows = []
    for i, case in enumerate(tests, start=1):
        rows.append(evaluate_case(bot, case, top_k, threshold))
        if progress:
            progress(i, len(tests))
        if delay:
            time.sleep(delay)
    return rows


def summarise(rows):
    retr = [r for r in rows if r["retrieval_ok"] is not None]
    fb = [r for r in rows if r.get("expect_fallback")]
    ans = [r for r in rows if not r.get("expect_fallback")]
    pct = lambda part, whole: round(100 * len(part) / len(whole), 1) if whole else 0.0
    return {"total": len(rows), "passed": sum(r["passed"] for r in rows),
            "pass_rate": pct([r for r in rows if r["passed"]], rows),
            "retrieval_accuracy": pct([r for r in retr if r["retrieval_ok"]], retr),
            "answer_accuracy": pct([r for r in ans if r["passed"]], ans),
            "fallback_accuracy": pct([r for r in fb if r["passed"]], fb)}


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def to_markdown(rows, meta: dict) -> str:
    s = summarise(rows)
    lines = [
        "# Test Report - RAG Dataset Chatbot", "",
        f"- Generated: {datetime.now():%Y-%m-%d %H:%M}",
        f"- Dataset: `{meta.get('dataset', '')}`",
        f"- LLM: {meta.get('llm', '')}",
        f"- Embedding model: `{config.EMBEDDING_MODEL}`",
        f"- Top-k: {meta.get('top_k')} | Similarity threshold: {meta.get('threshold')}", "",
        "## Summary", "",
        "| Metric | Value |", "|---|---|",
        f"| Tests passed | {s['passed']} / {s['total']} ({s['pass_rate']}%) |",
        f"| Retrieval accuracy (correct record in top-k) | {s['retrieval_accuracy']}% |",
        f"| Answerable questions answered & grounded | {s['answer_accuracy']}% |",
        f"| Out-of-dataset questions correctly refused | {s['fallback_accuracy']}% |", "",
        "## Test Cases", "",
        "| # | Type | User Question | Expected Result | Actual Result | Retrieved IDs | Top Score | Grounded | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(rows, start=1):
        lines.append("| " + " | ".join(_cell(x) for x in [
            i, r["type"], r["question"], r["expected"], r["actual"],
            ", ".join(r["retrieved_ids"]) or "-", r["top_score"],
            "Yes" if r["grounded"] else "No", "✅ Pass" if r["passed"] else "❌ Fail"]) + " |")
    lines += ["", "## How results are judged", "",
              "- **Factual / paraphrased:** passes when a record with an expected id is retrieved above the threshold "
              "and the answer contains a key fact from that record (so it is grounded in the dataset).",
              "- **Out-of-dataset:** passes only when the chatbot returns exactly: "
              f"\"{config.FALLBACK}\"", ""]
    return "\n".join(lines)
