"""Command-line test run. Writes test_report.md with real results.
Usage:  python evaluate.py            (uses .env settings, provider auto)
        python evaluate.py --provider none     (retrieval-only, no LLM)"""
import argparse
import sys
from pathlib import Path

from src import config
from src.chatbot import RAGChatbot
from src.evaluation import load_tests, run_evaluation, summarise, to_markdown
from src.llm import create_llm
from src.pipeline import build_vector_store, load_and_prepare


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Evaluate the RAG chatbot")
    p.add_argument("--provider", default="auto", choices=["auto", "groq", "ollama", "none"])
    p.add_argument("--top-k", type=int, default=config.TOP_K)
    p.add_argument("--threshold", type=float, default=config.SIMILARITY_THRESHOLD)
    p.add_argument("--out", default="test_report.md")
    args = p.parse_args()

    print("Loading dataset and building index…")
    _, report, docs = load_and_prepare(config.DATA_PATH)
    print(f"  {report['original_rows']} rows -> {report['final_rows']} clean records "
          f"({report['duplicates_removed']} duplicates, {report['missing_answer_removed']} missing answers, "
          f"{report['empty_rows_removed']} empty rows removed)")
    store, cached = build_vector_store(docs, config.INDEX_DIR)
    print(f"  Vector index {'loaded from cache' if cached else 'built'}: {store.index.ntotal} vectors")

    llm, note = create_llm(args.provider)
    if note:
        print("NOTE:", note)
    print(f"LLM: {llm.name}\n")

    bot = RAGChatbot(store, llm, args.top_k, args.threshold)
    tests = load_tests()
    delay = 1.0 if llm.name.startswith("Groq") else 0.0
    rows = run_evaluation(bot, tests, args.top_k, args.threshold, delay=delay)
    for r in rows:
        print(f"[{'PASS' if r['passed'] else 'FAIL'}] {r['type']:<15} {r['question']}\n        -> {r['actual']}")

    md = to_markdown(rows, {"dataset": config.DATA_PATH.name, "llm": llm.name,
                            "top_k": args.top_k, "threshold": args.threshold})
    Path(args.out).write_text(md, encoding="utf-8")
    s = summarise(rows)
    print(f"\n{s['passed']}/{s['total']} passed. Report written to {args.out}")


if __name__ == "__main__":
    main()
