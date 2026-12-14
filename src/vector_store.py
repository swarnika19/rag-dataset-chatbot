"""Step 4 - FAISS vector index (cosine similarity) that is saved to disk and reused."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import faiss
import numpy as np


class FaissVectorStore:
    def __init__(self, dim: int):
        self.dim = dim
        self.index = faiss.IndexFlatIP(dim)  # inner product on normalised vectors = cosine
        self.documents: list[dict] = []

    def add(self, embeddings: np.ndarray, documents: list[dict]):
        if embeddings.shape[1] != self.dim:
            raise ValueError(f"Embedding dim {embeddings.shape[1]} != index dim {self.dim}")
        if len(embeddings) != len(documents):
            raise ValueError("Each embedding needs exactly one document")
        self.index.add(np.ascontiguousarray(embeddings, dtype="float32"))
        self.documents.extend(documents)

    def search(self, query_vector: np.ndarray, k: int):
        k = min(k, self.index.ntotal)
        if k <= 0:
            return []
        scores, ids = self.index.search(np.ascontiguousarray(query_vector.reshape(1, -1), dtype="float32"), k)
        results = []
        for rank, (score, idx) in enumerate(zip(scores[0], ids[0]), start=1):
            if idx == -1:
                continue
            doc = dict(self.documents[idx])
            doc.update(score=float(score), rank=rank)
            results.append(doc)
        return results

    def save(self, directory, fingerprint: str):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(directory / "index.faiss"))
        meta = {"fingerprint": fingerprint, "dim": self.dim, "documents": self.documents}
        (directory / "documents.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, directory, fingerprint: str):
        directory = Path(directory)
        index_path, docs_path = directory / "index.faiss", directory / "documents.json"
        if not (index_path.exists() and docs_path.exists()):
            return None
        try:
            meta = json.loads(docs_path.read_text(encoding="utf-8"))
            if meta.get("fingerprint") != fingerprint:
                return None  # dataset or model changed -> rebuild
            store = cls(meta["dim"])
            store.index = faiss.read_index(str(index_path))
            store.documents = meta["documents"]
            return store if store.index.ntotal == len(store.documents) else None
        except Exception:
            return None


def fingerprint_documents(documents, model_name: str) -> str:
    h = hashlib.sha256(model_name.encode("utf-8"))
    for doc in documents:
        h.update(doc["text"].encode("utf-8"))
        h.update(doc["record_id"].encode("utf-8"))
    return h.hexdigest()
