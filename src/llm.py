"""Step 6/7 - LLM answer generation with a strict grounding prompt.
Providers (all free): Groq free-tier API, Ollama (local), or a no-LLM retrieval-only mode."""
from __future__ import annotations

import time

import requests

from . import config

FALLBACK = config.FALLBACK

SYSTEM_PROMPT = f"""You are a question-answering assistant for a dataset-based chatbot.
Follow these rules strictly:
1. Answer using ONLY the retrieved context records given in the user message.
2. Do NOT use general knowledge, outside facts or assumptions. Never invent names, numbers, dates, fees or policies.
3. If the context does not contain the answer, reply with exactly this sentence and nothing else:
{FALLBACK}
4. If the question asks for a specific detail (for example a fee, date, number or a specific group of students) and that exact detail is not in the context, reply with the sentence above, even if related records were retrieved.
5. Keep the answer concise (1-4 sentences or a short list) and end it with the record numbers you used, like [Record 1]."""


def build_user_prompt(question: str, contexts: list[dict]) -> str:
    blocks = []
    for i, ctx in enumerate(contexts, start=1):
        blocks.append(f"[Record {i}] (dataset id {ctx['record_id']}, similarity {ctx['score']:.2f})\n{ctx['text']}")
    context = "\n\n".join(blocks)
    return (f"Retrieved context:\n{context}\n\n"
            f"Question: {question}\n\n"
            f'Answer using only the context above. If the answer is not there, reply exactly: "{FALLBACK}"')


def _messages(question, contexts):
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(question, contexts)}]


class ExtractiveLLM:
    """No-LLM mode: returns the best-matching dataset answer verbatim (always grounded,
    but cannot judge whether a related record really answers the question)."""
    name = "No LLM (retrieval only)"

    def generate(self, question: str, contexts: list[dict]) -> str:
        return f"{contexts[0]['answer']} [Record 1]"


class GroqLLM:
    PREFERRED = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "openai/gpt-oss-20b", "openai/gpt-oss-120b"]

    def __init__(self, api_key: str, model: str):
        from groq import Groq
        self.client = Groq(api_key=api_key)
        self.model = model

    @property
    def name(self):
        return f"Groq · {self.model}"

    def _call(self, messages):
        resp = self.client.chat.completions.create(
            model=self.model, messages=messages, temperature=0, max_tokens=512)
        return (resp.choices[0].message.content or "").strip()

    def _pick_available_model(self):
        ids = [m.id for m in self.client.models.list().data]
        for model in self.PREFERRED:
            if model in ids:
                return model
        for model in ids:
            if ("llama" in model or "gpt-oss" in model) and "guard" not in model:
                return model
        return None

    def generate(self, question: str, contexts: list[dict]) -> str:
        messages = _messages(question, contexts)
        for attempt in range(3):
            try:
                return self._call(messages)
            except Exception as exc:
                msg = str(exc).lower()
                if "model" in msg and any(s in msg for s in ("not found", "decommission", "does not exist", "not exist")):
                    replacement = self._pick_available_model()  # model retired -> switch automatically
                    if replacement and replacement != self.model:
                        self.model = replacement
                        continue
                if ("rate" in msg or "429" in msg) and attempt < 2:
                    time.sleep(6 * (attempt + 1))  # free-tier rate limit -> wait and retry
                    continue
                if "401" in msg or "invalid api key" in msg:
                    raise RuntimeError("Groq rejected the API key. Check GROQ_API_KEY in your .env file.") from exc
                raise
        raise RuntimeError("Groq request failed after retries.")


class OllamaLLM:
    def __init__(self, url: str, model: str):
        self.url, self.model = url, model

    @property
    def name(self):
        return f"Ollama · {self.model}"

    def generate(self, question: str, contexts: list[dict]) -> str:
        r = requests.post(f"{self.url}/api/chat", timeout=180, json={
            "model": self.model, "messages": _messages(question, contexts),
            "stream": False, "options": {"temperature": 0}})
        if r.status_code == 404:
            raise RuntimeError(f"Ollama model '{self.model}' not found. Run: ollama pull {self.model}")
        r.raise_for_status()
        return r.json()["message"]["content"].strip()


def ollama_available(url: str = config.OLLAMA_URL, timeout: float = 1.5) -> bool:
    try:
        return requests.get(f"{url}/api/tags", timeout=timeout).ok
    except requests.RequestException:
        return False


def create_llm(provider: str = "auto", groq_key: str | None = None):
    """Return (llm, note). provider: auto | groq | ollama | none."""
    key = (groq_key or config.GROQ_API_KEY or "").strip()
    if provider in ("auto", "groq") and key:
        return GroqLLM(key, config.GROQ_MODEL), None
    if provider == "groq":
        return ExtractiveLLM(), "No Groq API key found, so the app is in retrieval-only mode. Get a free key at console.groq.com/keys."
    if provider in ("auto", "ollama"):
        if ollama_available():
            return OllamaLLM(config.OLLAMA_URL, config.OLLAMA_MODEL), None
        if provider == "ollama":
            return ExtractiveLLM(), f"Ollama is not running at {config.OLLAMA_URL}, so the app is in retrieval-only mode."
    if provider == "auto":
        return ExtractiveLLM(), ("No Groq key and no Ollama found, so the app is in retrieval-only mode. "
                                 "Add a free Groq key (console.groq.com/keys) for full LLM answers.")
    return ExtractiveLLM(), None
