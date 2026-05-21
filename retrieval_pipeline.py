"""
Phase 3: RAG Retrieval Pipeline
================================

Handles the query -> embedding -> ChromaDB search -> model-grouped results
pipeline that feeds the frontend UI.

Result shape per model (consumed directly by the UI render layer):
------------------------------------------------------------------
{
    "model":          str,
    "vendor":         str,
    "airtel_bought":  bool,
    "source_file":    str,
    "full_name":      str,
    "relevant_pages": [int],
    "page_range":     str,
    "top_score":      float | None,
    "matched_chunks": [ {"page": int, "text": str, "score": float} ],
    "all_chunks":     [ {"page": int, "text": str, "score": float|None} ]
        ↑ Every page belonging to this model, sorted by page number.
          score is the semantic similarity if the page was a matched chunk,
          else None (page was indexed but not retrieved for this query).
}
"""
import os
os.environ["HF_HUB_OFFLINE"] = "1"

from collections import defaultdict
from typing import Optional

import chromadb
from sentence_transformers import SentenceTransformer


EMBED_MODEL = "BAAI/bge-large-en-v1.5"
COLLECTION_NAME = "radio_chunks"
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

_embedder_cache: Optional[SentenceTransformer] = None


def _get_embedder() -> SentenceTransformer:
    global _embedder_cache
    if _embedder_cache is None:
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _embedder_cache = SentenceTransformer(
            EMBED_MODEL,
            device=device,
            local_files_only=True,
        )
    return _embedder_cache


def _detect_rru_in_query(query: str, db_path: str) -> str | None:
    """Match query string against rru_names in SQLite. Returns first match."""
    import sqlite3
    conn = sqlite3.connect(db_path)
    cur = conn.execute("SELECT DISTINCT rru_name FROM radio_specs WHERE rru_name IS NOT NULL")
    all_names = sorted([row[0].strip() for row in cur if row[0]], key=len, reverse=True)
    conn.close()
    query_lower = query.lower()
    for name in all_names:
        if name.lower() in query_lower:
            return name
    return None


def _fetch_excel_rows(db_path: str, rru_name: str) -> list[dict]:
    """Fetch all SQLite rows for a given RRU name."""
    import sqlite3
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.execute(
        "SELECT * FROM radio_specs WHERE LOWER(rru_name) LIKE LOWER(?)",
        (f"%{rru_name.strip()}%",)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def retrieve_models(
    query: str,
    chroma_dir: str,
    db_path: str,
    top_k_chunks: int = 60,
    top_n_models: int = 10,
    filters: dict = None, # type: ignore
) -> list:
    embedder = _get_embedder()
    client = chromadb.PersistentClient(path=str(chroma_dir))
    collection = client.get_collection(COLLECTION_NAME)

    query_vec = embedder.encode(
        QUERY_INSTRUCTION + query,
        normalize_embeddings=True,
    ).tolist()

    if filters:
        results = collection.query(
            query_embeddings=[query_vec],
            n_results=top_k_chunks,
            include=["metadatas", "documents", "distances"],
            where=filters,
        )
    else:
        results = collection.query(
            query_embeddings=[query_vec],
            n_results=top_k_chunks,
            include=["metadatas", "documents", "distances"],
        )

    metadatas = results["metadatas"][0]  # type: ignore
    documents = results["documents"][0]  # type: ignore
    distances = results["distances"][0]  # type: ignore

    model_hits = defaultdict(lambda: {
        "chunks": [],
        "scores": [],
        "metadata": None,
    })

    for meta, doc, dist in zip(metadatas, documents, distances):
        score = round(1.0 - dist, 4)
        model_key = f"{meta['vendor']}::{meta['model']}"

        model_hits[model_key]["chunks"].append({
            "page":  meta["page_number"],
            "text":  doc,
            "score": score,
        })
        model_hits[model_key]["scores"].append(score)

        if model_hits[model_key]["metadata"] is None:
            model_hits[model_key]["metadata"] = meta

    ranked = []

    for data in model_hits.values():
        meta          = data["metadata"]
        matched_pages = sorted({c["page"] for c in data["chunks"]})

        # ── Fetch ALL chunks for this model from ChromaDB ─────────────────────
        # FIX: previously only "metadatas" was requested here, so page text was
        # unavailable for non-matched pages.  Adding "documents" gives us the
        # full text for every indexed page of this model, enabling the UI to
        # display the complete document — not just the semantically matched hits.
        model_all = collection.get(
            where={
                "$and": [
                    {"vendor": meta["vendor"]},
                    {"model":  meta["model"]},
                ]
            },
            include=["metadatas", "documents"],   # ← was ["metadatas"] only
        )

        # Build a page→score lookup for matched chunks so we can annotate each
        # all_chunk entry with its similarity score if it was a match.
        matched_score_by_page = {c["page"]: c["score"] for c in data["chunks"]}

        # all_chunks: every page this model has in ChromaDB, sorted by page number.
        # score is the retrieval similarity when the page was a match, else None.
        all_chunks_raw = sorted(
            [
                {
                    "page":  m["page_number"],
                    "text":  doc,
                    "score": matched_score_by_page.get(m["page_number"]),  # None if not a match
                }
                for m, doc in zip(
                    model_all["metadatas"],   # type: ignore
                    model_all["documents"],   # type: ignore
                )
            ],
            key=lambda x: x["page"],
        )

        all_model_pages = [c["page"] for c in all_chunks_raw]

        if all_model_pages:
            first_page = all_model_pages[0]
            last_page  = all_model_pages[-1]

            if meta["vendor"] == "Ericsson":
                display_pages = list(range(1, last_page + 1))
                page_range = f"1–{last_page}" if last_page > 1 else "1"
            else:
                display_pages = list(range(first_page, last_page + 1))
                page_range = (
                    f"{first_page}–{last_page}"
                    if first_page != last_page
                    else str(first_page)
                )
        else:
            # Fallback: only matched pages available
            display_pages = matched_pages
            if not matched_pages:
                page_range = ""
            elif matched_pages[0] == matched_pages[-1]:
                page_range = str(matched_pages[0])
            else:
                page_range = f"{matched_pages[0]}–{matched_pages[-1]}"

        ranked.append({
            "model":          meta["model"],
            "vendor":         meta["vendor"],
            "airtel_bought":  meta["airtel_bought"],
            "source_file":    meta["source_file"],
            "full_name":      meta.get("full_name", ""),
            "relevant_pages": display_pages,
            "page_range":     page_range,
            "top_score":      round(max(data["scores"]), 4),
            "matched_chunks": sorted(data["chunks"], key=lambda x: x["page"]),
            "all_chunks":     all_chunks_raw,   # ← NEW: all pages with text
        })

    ranked.sort(key=lambda x: x["top_score"], reverse=True)
    ranked = ranked[:top_n_models]

    # ── Excel-only fallback ───────────────────────────────────────────────────
    if db_path:
        detected = _detect_rru_in_query(query, db_path)
        if detected:
            already_present = any(
                detected.lower() in r["model"].lower() for r in ranked
            )
            if not already_present:
                rows = _fetch_excel_rows(db_path, detected)
                if rows:
                    first = rows[0]
                    ranked.insert(0, {
                        "model":          first.get("rru_name", detected),
                        "vendor":         first.get("oem", "Unknown"),
                        "airtel_bought":  True,
                        "pdf_available":  False,
                        "source_file":    "Excel DB (radio_specs.db)",
                        "full_name":      first.get("rru_name", detected),
                        "relevant_pages": [],
                        "page_range":     "N/A",
                        "top_score":      None,
                        "matched_chunks": [],
                        "all_chunks":     [],
                        "excel_rows":     rows,
                    })

    return ranked


def airtel_only_filter() -> dict:
    return {"airtel_bought": True}


def vendor_filter(vendor: str) -> dict:
    return {"vendor": vendor}


def airtel_vendor_filter(vendor: str) -> dict:
    return {"$and": [{"airtel_bought": True}, {"vendor": vendor}]}


if __name__ == "__main__":
    import sys

    CHROMA_DIR = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\ahemv2\outputs\chromadb"

    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "maximum output power and frequency band in Nokia"
    print(f"\nQuery : {query!r}")
    print("─" * 60)

    hits = retrieve_models(
        query=query,
        chroma_dir=CHROMA_DIR,
        db_path=r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\ahemv2\outputs\radio_specs.db",
        top_k_chunks=60,
        top_n_models=10,
    )

    for rank, r in enumerate(hits, 1):
        bought = "✓ Airtel" if r["airtel_bought"] else "✗"
        print(
            f"  [{rank:2d}] {r['vendor']:10s}  {r['model']:20s}  "
            f"pages {r['page_range']:>12s}  "
            f"({len(r['relevant_pages'])} total, {len(r['matched_chunks'])} matched, "
            f"{len(r['all_chunks'])} with text)  "
            f"score={r['top_score']}  {bought}"
        )
        if r["full_name"]:
            print(f"         {r['full_name']}")