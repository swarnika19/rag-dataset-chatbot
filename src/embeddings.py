"""Step 3 - Sentence-Transformers embeddings (same model for documents and queries)."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from . import config


@lru_cache(maxsize=2)
def get_model(model_name: str = config.EMBEDDING_MODEL):
    from sentence_transformers import SentenceTransformer  # heavy import, load lazily
    return SentenceTransformer(model_name)


def embed_texts(texts, model_name: str = config.EMBEDDING_MODEL, batch_size: int = 32) -> np.ndarray:
    """Return L2-normalised float32 vectors, so inner product == cosine similarity."""
    vectors = get_model(model_name).encode(
        list(texts), batch_size=batch_size, normalize_embeddings=True,
        convert_to_numpy=True, show_progress_bar=False)
    return np.asarray(vectors, dtype="float32")


def embed_query(query: str, model_name: str = config.EMBEDDING_MODEL) -> np.ndarray:
    return embed_texts([query], model_name)
