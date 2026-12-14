"""Step 8 - Grounded answering: threshold gate -> strict LLM prompt -> fallback check."""
from __future__ import annotations

from . import config
from .retriever import Retriever


def normalise_answer(raw: str) -> str:
    text = (raw or "").strip()
    if not text or "could not find this information" in text.lower():
        return config.FALLBACK
    return text


class RAGChatbot:
    def __init__(self, store, llm, top_k: int = config.TOP_K, threshold: float = config.SIMILARITY_THRESHOLD):
        self.retriever = Retriever(store)
        self.llm = llm
        self.top_k = top_k
        self.threshold = threshold

    def ask(self, question: str, top_k: int | None = None, threshold: float | None = None) -> dict:
        top_k = top_k or self.top_k
        threshold = self.threshold if threshold is None else threshold
        result = {"question": question, "answer": config.FALLBACK, "sources": [], "candidates": [],
                  "status": "fallback", "reason": "", "llm": self.llm.name, "error": None}

        q = (question or "").strip()
        if not q:
            result.update(answer="Please type a question.", status="empty")
            return result

        # Guard 1: similarity threshold - weak matches never reach the LLM.
        relevant, candidates = self.retriever.retrieve(q, top_k, threshold)
        result["candidates"] = candidates
        if not relevant:
            result["reason"] = f"No dataset record reached the similarity threshold ({threshold:.2f})."
            return result

        # Guard 2: strict prompt - only retrieved context is given to the LLM.
        try:
            raw = self.llm.generate(q, relevant)
        except Exception as exc:
            result.update(status="error", error=str(exc), sources=relevant,
                          answer=f"⚠️ The language model request failed: {exc}")
            return result

        # Guard 3: if the LLM says the context lacks the answer, return the exact fallback.
        answer = normalise_answer(raw)
        if answer == config.FALLBACK:
            result["reason"] = "Related records were retrieved, but they do not contain the answer."
            return result

        result.update(answer=answer, sources=relevant, status="answered")
        return result
