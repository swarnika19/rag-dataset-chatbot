# 🎓 RAG Dataset Chatbot

A Retrieval-Augmented Generation (RAG) chatbot that answers questions **strictly from a supplied dataset** (a College FAQ CSV by default). If the answer is not in the dataset, it replies:

> I could not find this information in the provided dataset.

**Everything is free**: open-source embeddings, a local FAISS index, and a free LLM (Groq free tier or local Ollama). No paid API is used anywhere.

## Features
- Dataset loading (CSV / JSON / JSON Lines) with cleaning: empty rows, missing answers, duplicates (case/space-insensitive)
- Records converted to searchable documents (long text auto-chunked, source ids preserved)
- Sentence-Transformers embeddings (`all-MiniLM-L6-v2`), computed once and cached on disk
- FAISS cosine-similarity vector index with top-k retrieval
- Three layers of hallucination protection (see below)
- Streamlit chat UI: history, clear chat, loading spinner, error messages, example questions
- **Bonus:** source rows + similarity scores, `[Record n]` citations, upload-your-own dataset, multiple LLM options (Groq / Ollama / retrieval-only), evaluation page

## Architecture
```
User question → Embedding model → FAISS index → Top-k records → threshold filter
   → LLM prompt (context only) → fallback check → Streamlit UI
```

## Quick start (just run it)

**Requirements:** Python 3.10 – 3.12 and an internet connection for the first run (downloads packages and the ~90 MB embedding model once).

| OS | Do this |
|---|---|
| Windows | Double-click **`run.bat`** |
| macOS / Linux | `./run.sh` |

The script creates a virtual environment, installs dependencies, and opens the app at http://localhost:8501.

### Get a free LLM (pick one)
1. **Groq (recommended, free, no card):** create a key at https://console.groq.com/keys, then paste it into the app sidebar **or** into the `.env` file (`GROQ_API_KEY=...`).
2. **Ollama (fully local, no key):** install https://ollama.com, run `ollama pull llama3.2`, keep Ollama running. Choose "Ollama" in the sidebar.
3. **No LLM:** the app still runs in *retrieval-only* mode (returns the best-matching dataset answer). It is grounded, but it **cannot** refuse related-but-unanswerable questions like "hostel fee". Use Groq or Ollama for full behaviour and for your test report.

### Manual setup
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
streamlit run app.py
```

## Configuration (`.env`)
| Variable | Default | Meaning |
|---|---|---|
| `GROQ_API_KEY` | empty | Free Groq key. Never commit `.env` (it is in `.gitignore`) |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | Auto-switches to another available Llama/GPT-OSS model if this one is retired |
| `OLLAMA_URL` / `OLLAMA_MODEL` | `http://localhost:11434` / `llama3.2` | Local LLM |
| `TOP_K` | 3 | Records retrieved per question |
| `SIMILARITY_THRESHOLD` | 0.30 | Cosine score below which a record is ignored |

## How hallucination is prevented
1. **Similarity threshold:** if no record scores above the threshold, the fallback is returned without calling the LLM.
2. **Strict prompt:** only the retrieved records are sent; the LLM is told to use nothing else, never invent facts, and to output the exact fallback sentence otherwise (temperature 0).
3. **Output check:** if the LLM's reply says the information is missing, it is normalised to the exact fallback sentence.

## Testing & test report
- Test questions (15: factual, paraphrased, out-of-dataset) live in `tests/test_questions.json`.
- **Generate the real report:** `python evaluate.py` → writes `test_report.md` with actual answers, retrieved ids, grounding and pass/fail. Or open the **Evaluation** page in the app and download it.
- Tip: run it with Groq/Ollama active; use `--provider none` only to test retrieval.

## Sample questions
| Question | Expected |
|---|---|
| What courses are available? | Course list |
| Does the institution help students find jobs? (paraphrase) | Placement information |
| What is the admission eligibility for Computer Science? | 10+2 PCM, 60%, GITEE/JEE Main |
| What is the hostel fee? | Fallback (no fee in dataset) |
| What is the weather today? | Fallback |
| Who is the Prime Minister of India? | Fallback |

## Screenshots
Take these and save them in `screenshots/`: home page, a factual answer, a paraphrased answer, an unsupported question showing the fallback, and the sources expander.

## Project structure
```
rag-dataset-chatbot/
├── app.py                  # Streamlit chat UI
├── pages/1_Evaluation.py   # Evaluation page (bonus)
├── evaluate.py             # CLI test run → test_report.md
├── data/college_faq.csv    # Source dataset (includes a few duplicate/empty rows to show cleaning)
├── src/
│   ├── data_loader.py      # load + clean
│   ├── preprocessing.py    # records → documents/chunks
│   ├── embeddings.py       # Sentence-Transformers
│   ├── vector_store.py     # FAISS index (+ disk cache)
│   ├── retriever.py        # top-k + threshold
│   ├── llm.py              # Groq / Ollama / retrieval-only + grounding prompt
│   ├── chatbot.py          # grounded answering logic
│   ├── pipeline.py, evaluation.py, ui.py, config.py
├── tests/test_questions.json
├── requirements.txt, .env.example, .gitignore, run.bat, run.sh
└── test_report.md
```

## Troubleshooting
- **First start is slow:** packages and the embedding model download once; later starts take seconds.
- **`faiss` install error:** use Python 3.10–3.12.
- **Groq rate-limit message:** free tier has limits; the app retries automatically, or wait a minute.
- **Changed the dataset?** The index rebuilds automatically (it is fingerprinted). To force it, delete the `vector_index/` folder.
- **Pushing to GitHub:** `.env` and `vector_index/` are git-ignored, so no keys are uploaded.
