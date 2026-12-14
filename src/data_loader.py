"""Step 1 - Load a CSV/JSON dataset and clean missing / duplicate records."""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

import pandas as pd

QUESTION_CANDIDATES = ["question", "questions", "query", "q", "faq", "title", "prompt"]
ANSWER_CANDIDATES = ["answer", "answers", "response", "a", "reply", "description", "content", "text"]
ID_CANDIDATES = ["id", "record_id", "row_id", "faq_id"]
_NULL_STRINGS = {"", "nan", "none", "null", "n/a"}


def _find_column(columns, candidates):
    lookup = {str(c).strip().lower(): c for c in columns}
    for cand in candidates:
        if cand in lookup:
            return lookup[cand]
    return None


def _clean_cell(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return None if text.lower() in _NULL_STRINGS else text


def read_raw(source, filename: str | None = None) -> pd.DataFrame:
    """Read a CSV or JSON file from a path or a file-like object."""
    name = filename or getattr(source, "name", None) or str(source)
    ext = Path(name).suffix.lower()
    data = source.read() if hasattr(source, "read") else Path(source).read_bytes()
    if isinstance(data, str):
        data = data.encode("utf-8")

    if ext == ".csv":
        return pd.read_csv(io.BytesIO(data), dtype=str, keep_default_na=False,
                           encoding="utf-8-sig", encoding_errors="replace")
    if ext == ".json":
        text = data.decode("utf-8-sig", errors="replace")
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:  # JSON Lines
            return pd.read_json(io.StringIO(text), lines=True, dtype=False).astype(str)
        if isinstance(obj, dict):  # e.g. {"faqs": [...]}
            lists = [v for v in obj.values() if isinstance(v, list)]
            obj = lists[0] if lists else [obj]
        return pd.json_normalize(obj).astype(str)
    raise ValueError(f"Unsupported file type '{ext}'. Please use .csv or .json")


def clean_dataset(df: pd.DataFrame):
    """Return (clean_df, report). Removes empty rows, rows without answers and duplicates."""
    report = {"original_rows": int(len(df))}
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.loc[:, [c for c in df.columns if c and not c.lower().startswith("unnamed:")]]
    for col in df.columns:
        df[col] = df[col].map(_clean_cell)
    df = df.dropna(axis=1, how="all")

    id_col = _find_column(df.columns, ID_CANDIDATES)
    q_col = _find_column(df.columns, QUESTION_CANDIDATES)
    a_col = _find_column(df.columns, ANSWER_CANDIDATES)
    content_cols = [c for c in df.columns if c != id_col]
    if not content_cols:
        raise ValueError("The dataset has no text columns.")

    before = len(df)
    df = df.dropna(subset=content_cols, how="all")
    report["empty_rows_removed"] = before - len(df)

    before = len(df)
    if a_col:
        df = df.dropna(subset=[a_col])
    report["missing_answer_removed"] = before - len(df)

    # Duplicates are compared on content only (ignoring id, case and extra spaces).
    norm = df[content_cols].apply(
        lambda s: s.fillna("").str.lower().str.replace(r"\s+", " ", regex=True).str.strip())
    dup_mask = norm.duplicated(keep="first")
    report["duplicates_removed"] = int(dup_mask.sum())
    df = df[~dup_mask].copy()

    fallback_ids = (df.index + 1).astype(str)
    df["record_id"] = df[id_col].fillna(pd.Series(fallback_ids, index=df.index)) if id_col else fallback_ids
    df = df.reset_index(drop=True)

    report.update(final_rows=int(len(df)), question_col=q_col, answer_col=a_col,
                  id_col=id_col, columns=[c for c in df.columns if c != "record_id"])
    return df, report
