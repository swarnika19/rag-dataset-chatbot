"""Step 5 - Top-k semantic retrieval with a similarity threshold."""
from __future__ import annotations

from .embeddings import embed_query
from .vector_store import FaissVectorStore


class Retriever:
    def __init__(self, store: FaissVectorStore):
        self.store = store

    def retrieve(self, query: str, top_k: int, threshold: float):
        """Return (relevant, all_candidates). Only `relevant` (score >= threshold) reaches the LLM."""
        candidates = self.store.search(embed_query(query), top_k)
        relevant = [c for c in candidates if c["score"] >= threshold]
        return relevant, candidates
