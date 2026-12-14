"""Step 2 - Turn cleaned records into searchable text documents (chunks)."""
from __future__ import annotations

import pandas as pd


def _chunk_words(text: str, max_words: int, overlap: int):
    words = text.split()
    if len(words) <= max_words:
        return [text]
    chunks, step = [], max(1, max_words - overlap)
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + max_words]))
        if start + max_words >= len(words):
            break
    return chunks


def build_documents(df: pd.DataFrame, report: dict, max_words: int = 200, overlap: int = 40):
    """One record -> one document (long answers are split into overlapping chunks).
    Each document keeps its record_id so the UI can show the source row."""
    q_col, a_col, id_col = report["question_col"], report["answer_col"], report["id_col"]
    skip = {q_col, a_col, id_col, "record_id"}
    meta_cols = [c for c in df.columns if c not in skip]

    docs = []
    for _, row in df.iterrows():
        meta = {c: row[c] for c in meta_cols if isinstance(row[c], str) and row[c]}
        meta_text = " | ".join(f"{k.replace('_', ' ').title()}: {v}" for k, v in meta.items())
        question = row[q_col] if q_col and isinstance(row[q_col], str) else ""
        if a_col:
            body = row[a_col]
        else:  # generic dataset: every column becomes part of the text
            body, meta_text = meta_text, ""

        chunks = _chunk_words(body, max_words, overlap)
        for i, chunk in enumerate(chunks):
            parts = [p for p in (meta_text, f"Question: {question}" if question else "") if p]
            parts.append(f"Answer: {chunk}" if a_col else chunk)
            docs.append({
                "doc_id": len(docs),
                "record_id": str(row["record_id"]),
                "chunk": i + 1,
                "num_chunks": len(chunks),
                "question": question,
                "answer": chunk,
                "metadata": meta,
                "text": "\n".join(parts),
            })
    return docs
