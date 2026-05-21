# """
# Phase 2: RAG Pipeline — Embeddings & ChromaDB Storage
# ======================================================

# Model  : BAAI/bge-large-en-v1.5  (via sentence-transformers)
# Storage: ChromaDB PersistentClient — single "radio_chunks" collection

# Embed text strategy (Option B — context-prefixed):
#     "Vendor: {vendor}. Model: {model}. Section: {section}.\n\n{text}"

# Outputs
# -------
# outputs/chromadb/   ← persistent ChromaDB store on disk

# Usage
# -----
# python embed_pipeline.py
# (edit JSONL_PATH and OUTPUT_DIR at the top of main())
# """

# import json
# import time
# from pathlib import Path
# from typing import Any

# import chromadb
# from sentence_transformers import SentenceTransformer
# from tqdm import tqdm

# # ─── Config ───────────────────────────────────────────────────────────────────

# BATCH_SIZE      = 64                    # reduce to 16 if OOM on CPU
# EMBED_MODEL     = "BAAI/bge-large-en-v1.5"
# COLLECTION_NAME = "radio_chunks"

# # ─── Helpers ──────────────────────────────────────────────────────────────────

# def build_embed_text(chunk: dict) -> str:
#     """
#     Context-prefixed text for embedding.
#     Carrying vendor + model + section in the vector improves retrieval
#     precision for model-specific queries (e.g. "AIR 3219 output power").
#     """
#     vendor  = chunk.get("vendor",  "")
#     model   = chunk.get("model",   "")
#     section = chunk.get("section", "")
#     text    = chunk.get("text",    "")
#     return f"Vendor: {vendor}. Model: {model}. Section: {section}.\n\n{text}"


# def safe_meta(val: Any, default: Any) -> Any:
#     """
#     ChromaDB metadata only accepts str | int | float | bool.
#     Coerce None -> default.  All other values pass through as-is.
#     """
#     return default if val is None else val


# def chunk_to_metadata(chunk: dict) -> dict:
#     """
#     Flattens a chunk dict into ChromaDB-safe metadata.
#     Nokia-only fields are given sensible defaults for Ericsson chunks
#     so the schema stays uniform across the single collection.
#     """
#     return {
#         # ── Common (Ericsson + Nokia) ─────────────────────────────────
#         "vendor":        safe_meta(chunk.get("vendor"),        ""),
#         "model":         safe_meta(chunk.get("model"),         ""),
#         "source_file":   safe_meta(chunk.get("source_file"),   ""),
#         "page_number":   safe_meta(chunk.get("page_number"),   0),
#         "section_start_page": safe_meta(chunk.get("section_start_page"), 0),  # ← NEW
#         "section_end_page":   safe_meta(chunk.get("section_end_page"),   0),  # ← NEW
#         "section":       safe_meta(chunk.get("section"),       ""),
#         "airtel_bought": safe_meta(chunk.get("airtel_bought"), False),

#         # ── Nokia-specific (safe defaults for Ericsson chunks) ─────────
#         # full_name    → e.g. "7.1.1 AirScale RFM 6T6R B1/n1 480W (ARGA)"
#         # section_number → e.g. "7.1.1"
#         # total_pages_in_section → how many pages this model's section spans
#         # has_images / image_count → used by UI to show image indicator
#         "full_name":              safe_meta(chunk.get("full_name"),              ""),
#         "section_number":         safe_meta(chunk.get("section_number"),         ""),
#         "total_pages_in_section": safe_meta(chunk.get("total_pages_in_section"), 0),
#         "has_images":             safe_meta(chunk.get("has_images"),             False),
#         "image_count":            safe_meta(chunk.get("image_count"),            0),
#     }


# def load_jsonl(path: str) -> list:
#     chunks = []
#     with open(path, "r", encoding="utf-8") as f:
#         for line in f:
#             line = line.strip()
#             if line:
#                 chunks.append(json.loads(line))
#     return chunks


# # ─── Main ─────────────────────────────────────────────────────────────────────

# def main():
#     # ── Configure paths ───────────────────────────────────────────────────────
#     JSONL_PATH = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\ahemv2\outputs\radio_chunks.jsonl"
#     OUTPUT_DIR = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\ahemv2\outputs"
#     # ─────────────────────────────────────────────────────────────────────────

#     output_dir = Path(OUTPUT_DIR)
#     chroma_dir = output_dir / "chromadb"
#     chroma_dir.mkdir(parents=True, exist_ok=True)

#     # ── Step 1: Load chunks ───────────────────────────────────────────────────
#     print("\n[Step 1] Loading chunks from JSONL...")
#     chunks = load_jsonl(JSONL_PATH)
#     ericsson_count = sum(1 for c in chunks if c.get("vendor") == "Ericsson")
#     nokia_count    = sum(1 for c in chunks if c.get("vendor") == "Nokia")
#     print(f"  ✓ {len(chunks)} total chunks loaded")
#     print(f"    Ericsson: {ericsson_count} | Nokia: {nokia_count}")

#     # ── Step 2: Load embedding model ─────────────────────────────────────────
#     print(f"\n[Step 2] Loading embedding model: {EMBED_MODEL}...")
#     embedder = SentenceTransformer(EMBED_MODEL, device="cuda")
#     dim = embedder.get_embedding_dimension()
#     print(f"  ✓ Model ready | Embedding dim: {dim}")


#     embedder = SentenceTransformer(EMBED_MODEL)

#     # Add these two lines:
#     import torch
#     print(f"  Device: {embedder.device}")   # should print → device(type='cuda', index=0)

#     # ── Step 3: Build context-prefixed embed texts ────────────────────────────
#     print("\n[Step 3] Building context-prefixed embed texts...")
#     embed_texts = [build_embed_text(c) for c in chunks]
#     avg_len = sum(len(t) for t in embed_texts) / len(embed_texts)
#     print(f"  ✓ {len(embed_texts)} embed texts ready | avg length: {avg_len:.0f} chars")

#     # # ── Step 4: Encode in batches ─────────────────────────────────────────────
#     # print(f"\n[Step 4] Encoding with BATCH_SIZE={BATCH_SIZE}...")
#     # t0 = time.time()
#     # all_embeddings = []

#     # for i in tqdm(range(0, len(embed_texts), BATCH_SIZE), desc="  Embedding"):
#     #     batch = embed_texts[i : i + BATCH_SIZE]
#     #     vecs  = embedder.encode(
#     #         batch,
#     #         normalize_embeddings=True,   # L2 norm required for BGE cosine similarity
#     #         show_progress_bar=False,
#     #     )
#     #     all_embeddings.extend(vecs.tolist())

#     # elapsed = time.time() - t0
#     # print(f"  ✓ {len(all_embeddings)} embeddings generated in {elapsed:.1f}s "
#     #       f"({elapsed / len(all_embeddings) * 1000:.1f}ms/chunk)")

#     # ── Step 4: Encode in batches (GPU Optimized) ─────────────────────────────
#     print(f"\n[Step 4] Encoding with native batching (BATCH_SIZE={BATCH_SIZE})...")
#     t0 = time.time()
    
#     # Pass the entire list at once. The library will chunk it internally 
#     # and keep the GPU constantly fed with data.
#     vecs = embedder.encode(
#         embed_texts,
#         batch_size=BATCH_SIZE,
#         normalize_embeddings=True,
#         show_progress_bar=True, # This will show a native tqdm bar
#         device="cuda"
#     )
    
#     all_embeddings = vecs.tolist()

#     elapsed = time.time() - t0
#     print(f"  ✓ {len(all_embeddings)} embeddings generated in {elapsed:.1f}s "
#           f"({elapsed / len(all_embeddings) * 1000:.1f}ms/chunk)")

#     # ── Step 5: Initialise ChromaDB ───────────────────────────────────────────
#     print(f"\n[Step 5] Initialising ChromaDB at {chroma_dir}...")
#     client = chromadb.PersistentClient(path=str(chroma_dir))

#     # Idempotent: delete old collection if re-running the pipeline
#     existing_names = [c.name for c in client.list_collections()]
#     if COLLECTION_NAME in existing_names:
#         client.delete_collection(COLLECTION_NAME)
#         print(f"  ⚠  Deleted existing '{COLLECTION_NAME}' (re-run detected)")

#     collection = client.create_collection(
#         name=COLLECTION_NAME,
#         metadata={"hnsw:space": "cosine"},   # cosine distance for BGE vectors
#     )
#     print(f"  ✓ Collection '{COLLECTION_NAME}' created (cosine similarity)")

#     # ── Step 6: Upsert chunks into ChromaDB in batches ────────────────────────
#     print(f"\n[Step 6] Upserting {len(chunks)} chunks into ChromaDB...")
#     upsert_errors = []

#     for i in tqdm(range(0, len(chunks), BATCH_SIZE), desc="  Upserting"):
#         batch_chunks = chunks[i : i + BATCH_SIZE]
#         batch_embeds = all_embeddings[i : i + BATCH_SIZE]

#         try:
#             collection.upsert(
#                 ids        = [c["chunk_id"] for c in batch_chunks],
#                 embeddings = batch_embeds,
#                 documents  = [c["text"] for c in batch_chunks],       # raw text stored for UI display
#                 metadatas  = [chunk_to_metadata(c) for c in batch_chunks],
#             )
#         except Exception as e:
#             upsert_errors.append({"batch_start": i, "error": str(e)})
#             print(f"  ✗ Upsert error at batch {i}: {e}")

#     # ── Step 7: Verify ────────────────────────────────────────────────────────
#     final_count = collection.count()

#     print(f"\n{'=' * 60}")
#     print(f"  Phase 2 Complete!")
#     print(f"  Chunks embedded   : {len(all_embeddings)}")
#     print(f"  ChromaDB count    : {final_count}")
#     print(f"  Upsert errors     : {len(upsert_errors)}")
#     print(f"  Store location    : {chroma_dir}")
#     print(f"  Embedding dim     : {dim}")
#     print(f"{'=' * 60}\n")

#     if upsert_errors:
#         print("Upsert error details:")
#         for err in upsert_errors:
#             print(f"  batch {err['batch_start']}: {err['error']}")


# if __name__ == "__main__":
#     main()

"""
Phase 2: RAG Pipeline — Embeddings & ChromaDB Storage
======================================================

Model  : BAAI/bge-large-en-v1.5  (via sentence-transformers)
Storage: ChromaDB PersistentClient — single "radio_chunks" collection

Embed text strategy (Option B — context-prefixed):
    "Vendor: {vendor}. Model: {model}. Section: {section}.\n\n{text}"

Outputs
-------
outputs/chromadb/   ← persistent ChromaDB store on disk

Usage
-----
python embed_pipeline.py
(edit JSONL_PATH and OUTPUT_DIR at the top of main())
"""

import json
import time
# FIX: moved torch import to top-level; it was placed mid-function after an
#      overwriting model load, making it unreachable for the first load's device check.
import torch
from pathlib import Path
from typing import Any

import chromadb
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# ─── Config ───────────────────────────────────────────────────────────────────

BATCH_SIZE      = 64                    # reduce to 16 if OOM on CPU
EMBED_MODEL     = "BAAI/bge-large-en-v1.5"
COLLECTION_NAME = "radio_chunks"

# ─── Helpers ──────────────────────────────────────────────────────────────────

def build_embed_text(chunk: dict) -> str:
    """
    Context-prefixed text for embedding.
    Carrying vendor + model + section in the vector improves retrieval
    precision for model-specific queries (e.g. "AIR 3219 output power").
    """
    vendor  = chunk.get("vendor",  "")
    model   = chunk.get("model",   "")
    section = chunk.get("section", "")
    text    = chunk.get("text",    "")
    return f"Vendor: {vendor}. Model: {model}. Section: {section}.\n\n{text}"


def safe_meta(val: Any, default: Any) -> Any:
    """
    ChromaDB metadata only accepts str | int | float | bool.
    Coerce None -> default.  All other values pass through as-is.
    """
    return default if val is None else val


def chunk_to_metadata(chunk: dict) -> dict:
    """
    Flattens a chunk dict into ChromaDB-safe metadata.
    Nokia-only fields are given sensible defaults for Ericsson chunks
    so the schema stays uniform across the single collection.
    """
    return {
        # ── Common (Ericsson + Nokia) ─────────────────────────────────
        "vendor":        safe_meta(chunk.get("vendor"),        ""),
        "model":         safe_meta(chunk.get("model"),         ""),
        "source_file":   safe_meta(chunk.get("source_file"),   ""),
        "page_number":   safe_meta(chunk.get("page_number"),   0),
        "section_start_page": safe_meta(chunk.get("section_start_page"), 0),
        "section_end_page":   safe_meta(chunk.get("section_end_page"),   0),
        "section":       safe_meta(chunk.get("section"),       ""),
        "airtel_bought": safe_meta(chunk.get("airtel_bought"), False),

        # ── Nokia-specific (safe defaults for Ericsson chunks) ─────────
        "full_name":              safe_meta(chunk.get("full_name"),              ""),
        "section_number":         safe_meta(chunk.get("section_number"),         ""),
        "total_pages_in_section": safe_meta(chunk.get("total_pages_in_section"), 0),
        "has_images":             safe_meta(chunk.get("has_images"),             False),
        "image_count":            safe_meta(chunk.get("image_count"),            0),
    }


def load_jsonl(path: str) -> list:
    chunks = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    return chunks


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    # ── Configure paths ───────────────────────────────────────────────────────
    JSONL_PATH = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\ahemv2\outputs\radio_chunks.jsonl"
    OUTPUT_DIR = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\ahemv2\outputs"
    # ─────────────────────────────────────────────────────────────────────────

    output_dir = Path(OUTPUT_DIR)
    chroma_dir = output_dir / "chromadb"
    chroma_dir.mkdir(parents=True, exist_ok=True)

    # ── Step 1: Load chunks ───────────────────────────────────────────────────
    print("\n[Step 1] Loading chunks from JSONL...")
    chunks = load_jsonl(JSONL_PATH)
    ericsson_count = sum(1 for c in chunks if c.get("vendor") == "Ericsson")
    nokia_count    = sum(1 for c in chunks if c.get("vendor") == "Nokia")
    print(f"  ✓ {len(chunks)} total chunks loaded")
    print(f"    Ericsson: {ericsson_count} | Nokia: {nokia_count}")

    # ── Step 2: Load embedding model ─────────────────────────────────────────
    # FIX: was loaded twice — first with device="cuda", then immediately
    #      overwritten by SentenceTransformer(EMBED_MODEL) with no device arg,
    #      silently falling back to CPU. The subsequent encode(device="cuda")
    #      call would error or use the wrong device. Now loaded exactly once.
    print(f"\n[Step 2] Loading embedding model: {EMBED_MODEL}...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    embedder = SentenceTransformer(EMBED_MODEL, device=device)
    dim = embedder.get_embedding_dimension()
    print(f"  ✓ Model ready | Embedding dim: {dim} | Device: {embedder.device}")

    # ── Step 3: Build context-prefixed embed texts ────────────────────────────
    print("\n[Step 3] Building context-prefixed embed texts...")
    embed_texts = [build_embed_text(c) for c in chunks]
    avg_len = sum(len(t) for t in embed_texts) / len(embed_texts)
    print(f"  ✓ {len(embed_texts)} embed texts ready | avg length: {avg_len:.0f} chars")

    # ── Step 4: Encode in batches ─────────────────────────────────────────────
    print(f"\n[Step 4] Encoding with native batching (BATCH_SIZE={BATCH_SIZE})...")
    t0 = time.time()

    vecs = embedder.encode(
        embed_texts,
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=True,
        device=device,
    )

    all_embeddings = vecs.tolist()

    elapsed = time.time() - t0
    print(f"  ✓ {len(all_embeddings)} embeddings generated in {elapsed:.1f}s "
          f"({elapsed / len(all_embeddings) * 1000:.1f}ms/chunk)")

    # ── Step 5: Initialise ChromaDB ───────────────────────────────────────────
    print(f"\n[Step 5] Initialising ChromaDB at {chroma_dir}...")
    client = chromadb.PersistentClient(path=str(chroma_dir))

    existing_names = [c.name for c in client.list_collections()]
    if COLLECTION_NAME in existing_names:
        client.delete_collection(COLLECTION_NAME)
        print(f"  ⚠  Deleted existing '{COLLECTION_NAME}' (re-run detected)")

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    print(f"  ✓ Collection '{COLLECTION_NAME}' created (cosine similarity)")

    # ── Step 6: Upsert chunks into ChromaDB in batches ────────────────────────
    print(f"\n[Step 6] Upserting {len(chunks)} chunks into ChromaDB...")
    upsert_errors = []

    for i in tqdm(range(0, len(chunks), BATCH_SIZE), desc="  Upserting"):
        batch_chunks = chunks[i : i + BATCH_SIZE]
        batch_embeds = all_embeddings[i : i + BATCH_SIZE]

        try:
            collection.upsert(
                ids        = [c["chunk_id"] for c in batch_chunks],
                embeddings = batch_embeds,
                documents  = [c["text"] for c in batch_chunks],
                metadatas  = [chunk_to_metadata(c) for c in batch_chunks],
            )
        except Exception as e:
            upsert_errors.append({"batch_start": i, "error": str(e)})
            print(f"  ✗ Upsert error at batch {i}: {e}")

    # ── Step 7: Verify ────────────────────────────────────────────────────────
    final_count = collection.count()

    print(f"\n{'=' * 60}")
    print(f"  Phase 2 Complete!")
    print(f"  Chunks embedded   : {len(all_embeddings)}")
    print(f"  ChromaDB count    : {final_count}")
    print(f"  Upsert errors     : {len(upsert_errors)}")
    print(f"  Store location    : {chroma_dir}")
    print(f"  Embedding dim     : {dim}")
    print(f"{'=' * 60}\n")

    if upsert_errors:
        print("Upsert error details:")
        for err in upsert_errors:
            print(f"  batch {err['batch_start']}: {err['error']}")


if __name__ == "__main__":
    main()