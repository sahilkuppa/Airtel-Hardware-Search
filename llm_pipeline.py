"""
Phase 4: LLM Answer Generation
================================
Streams answers from a locally-running Llama 3.1 8B (via Ollama)
using RAG-retrieved chunks as grounded context.

Prerequisites
-------------
  1. Install Ollama  →  https://ollama.ai
  2. Pull the model  →  ollama pull llama3.1:8b
  3. Ollama auto-starts on most systems; or run: ollama serve
"""

import json
import requests
from typing import Generator

# ── Config ────────────────────────────────────────────────────────────────────
OLLAMA_BASE    = "http://localhost:11434"
OLLAMA_MODEL   = "llama3.1:8b"
MAX_CTX_CHARS  = 7000   # safe for 8B context window after system/user overhead
MAX_CHUNKS_PER_MODEL = 3  # top-N matched chunks per model used as context

SYSTEM_PROMPT = (
    "You are a telecom RF expert assistant for Airtel, specializing in "
    "Radio Remote Units (RRUs) from Nokia and Ericsson. "
    "Answer questions strictly from the provided documentation excerpts. "
    "Be precise and technical. Mention specific models and specs when relevant. "
    "If the answer is not in the context, say so clearly — do not guess."
)
# ─────────────────────────────────────────────────────────────────────────────


def check_health() -> tuple[bool, str]:
    """Returns (ok, message). Call once at app startup to surface issues early."""
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=4)
        r.raise_for_status()
        available = [m["name"] for m in r.json().get("models", [])]
        if any("llama3.1" in m for m in available):
            return True, f"Ollama ✓  —  {OLLAMA_MODEL}"
        return False, (
            f"Model not found. Run: `ollama pull {OLLAMA_MODEL}`\n"
            f"Available: {available or 'none'}"
        )
    except requests.exceptions.ConnectionError:
        return False, "Ollama not running. Start with: `ollama serve`"
    except Exception as e:
        return False, f"Ollama health check failed: {e}"


# ── Context builder ───────────────────────────────────────────────────────────

def _build_context(results: list) -> str:
    """
    Assembles a context string from the top retrieved models.
    Uses matched_chunks (semantically scored), trimmed to MAX_CTX_CHARS.
    """
    blocks = []
    total  = 0

    for res in results:
        bought  = "In Airtel portfolio" if res["airtel_bought"] else "Not in Airtel portfolio"
        header  = f"[{res['vendor']} {res['model']} | {bought} | {res['source_file']}]"

        # Use the highest-scoring chunks only
        chunks = sorted(
            res.get("matched_chunks", []),
            key=lambda c: c.get("score") or 0,
            reverse=True
        )[:MAX_CHUNKS_PER_MODEL]

        if not chunks:
            continue

        lines = [header]
        for c in chunks:
            lines.append(f"  Page {c['page']} (score {c['score']:.3f}): {c['text'][:500]}")

        block = "\n".join(lines)

        if total + len(block) > MAX_CTX_CHARS:
            remaining = MAX_CTX_CHARS - total
            if remaining > 300:
                blocks.append(block[:remaining] + " [truncated]")
            break

        blocks.append(block)
        total += len(block)

    return "\n\n".join(blocks) if blocks else "No relevant documentation found."


# ── Prompt builder ────────────────────────────────────────────────────────────

def _build_prompt(query: str, context: str) -> str:
    """Llama 3.1 chat template format."""
    return (
        "<|begin_of_text|>"
        "<|start_header_id|>system<|end_header_id|>\n"
        f"{SYSTEM_PROMPT}"
        "<|eot_id|>"
        "<|start_header_id|>user<|end_header_id|>\n\n"
        "Relevant documentation excerpts:\n"
        "---\n"
        f"{context}\n"
        "---\n\n"
        f"Question: {query}"
        "<|eot_id|>"
        "<|start_header_id|>assistant<|end_header_id|>\n"
    )


# ── Public API ────────────────────────────────────────────────────────────────

def stream_answer(
    query: str,
    results: list,
    temperature: float = 0.1,
    max_tokens: int    = 1024,
) -> Generator[str, None, None]:
    """
    Streams LLM answer tokens for a query + retrieval results.

    Designed for Streamlit's st.write_stream():
        with st.chat_message("assistant"):
            st.write_stream(stream_answer(query, results))

    Yields
    ------
    str tokens as they arrive from Ollama. On connection failure,
    yields a single error string so the UI degrades gracefully.
    """
    context = _build_context(results)
    prompt  = _build_prompt(query, context)

    payload = {
        "model":  OLLAMA_MODEL,
        "prompt": prompt,
        "stream": True,
        "options": {
            "temperature":    temperature,
            "num_predict":    max_tokens,
            "top_p":          0.9,
            "repeat_penalty": 1.1,
        },
    }

    try:
        resp = requests.post(
            f"{OLLAMA_BASE}/api/generate",
            json=payload,
            stream=True,
            timeout=120,
        )
        resp.raise_for_status()
    except requests.exceptions.ConnectionError:
        yield "⚠️ Ollama is not running. Start it with: `ollama serve`"
        return
    except Exception as e:
        yield f"⚠️ LLM request failed: {e}"
        return

    for line in resp.iter_lines():
        if not line:
            continue
        data = json.loads(line)
        token = data.get("response", "")
        if token:
            yield token
        if data.get("done"):
            break
