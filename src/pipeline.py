"""Glue: dataset -> documents -> embeddings -> FAISS index (cached on disk)."""
from __future__ import annotations

from . import config
from .data_loader import clean_dataset, read_raw
from .embeddings import embed_texts
from .preprocessing import build_documents
from .vector_store import FaissVectorStore, fingerprint_documents


def load_and_prepare(source=config.DATA_PATH, filename: str | None = None):
    raw = read_raw(source, filename)
    df, report = clean_dataset(raw)
    docs = build_documents(df, report)
    if not docs:
        raise ValueError("No usable records were found in the dataset.")
    report["documents"] = len(docs)
    return df, report, docs


def build_vector_store(docs, cache_dir=None):
    """Return (store, loaded_from_cache). Embeddings are computed once and reused."""
    fingerprint = fingerprint_documents(docs, config.EMBEDDING_MODEL)
    if cache_dir:
        store = FaissVectorStore.load(cache_dir, fingerprint)
        if store is not None:
            return store, True
    embeddings = embed_texts([d["text"] for d in docs])
    store = FaissVectorStore(embeddings.shape[1])
    store.add(embeddings, docs)
    if cache_dir:
        store.save(cache_dir, fingerprint)
    return store, False
