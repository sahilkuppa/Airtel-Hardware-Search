import fitz  # PyMuPDF
import json
import re
from pathlib import Path
from utils.text_clean import clean_text, extract_section_title

_BAND_SUFFIX_RE = re.compile(
    r"(?:\s+(?:[Bb]\d+[A-Z0-9/]*|n\d+[A-Z0-9/]*))+$"
)


def extract_model_from_filename(filename: str) -> str:
    """
    Derives a clean RRU model name from the Ericsson PDF filename.

    Strategy
    --------
    1. Normalise separators (-, _) to spaces.
    2. Expand "Antenna Integrated Radio Unit …" → "AIR".
    3. Strip noise words: "Radio", "Description", "Product".
    4. Strip trailing frequency-band designators (B1, n78, B41K, etc.).
    5. Collapse whitespace and upper-case.

    Examples
    --------
    "Radio-Description-4418.pdf"                          → "4418"
    "Radio-Description-4451-HP.pdf"                       → "4451 HP"
    "Antenna-Integrated-Radio-Unit-Description-3219.pdf"  → "AIR 3219"
    "AIR-3219-B41K-Product-Description.pdf"               → "AIR 3219"
    "Radio-6626-B1B3.pdf"                                 → "6626"
    """
    stem = Path(filename).stem
    stem = stem.replace("-", " ").replace("_", " ")

    # 1. Antenna Integrated Radio Unit → AIR (do this first, before stripping "Radio")
    stem = re.sub(
        r"Antenna\s+Integrated\s+Radio\s+Unit(?:\s+Description)?",
        "AIR", stem, flags=re.IGNORECASE
    )

    # 2. Strip noise words (order matters — most specific first)
    stem = re.sub(r"\bProduct\s+Description\b", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"\bRadio\s+Description\b",   "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"\bDescription\b",           "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"\bProduct\b",               "", stem, flags=re.IGNORECASE)
    # Strip lone "Radio" only when it is not part of "AIR … Radio …" or similar
    stem = re.sub(r"(?<!\bAI)\bRadio\b",        "", stem, flags=re.IGNORECASE)

    # 3. Strip trailing frequency-band designators
    stem = _BAND_SUFFIX_RE.sub("", stem)

    stem = re.sub(r"\s+", " ", stem).strip()
    return stem.upper()


def extract_model_from_toc(doc: fitz.Document) -> str | None:
    """
    Looks for a model name in the PDF Table of Contents.
    Returns the first TOC title that contains a 4-digit number, or None.
    """
    toc = doc.get_toc()
    for _level, title, _page in toc:
        # A title like "Radio 4418 Product Description" or "AIR 3219"
        match = re.search(r"\b(AIR\s+\d{3,5}|\d{4,5}(?:\s+[A-Z]{1,4})?)\b", title, re.IGNORECASE)
        if match:
            candidate = _BAND_SUFFIX_RE.sub("", match.group(1)).strip()
            return candidate.upper()
    return None


def extract_toc_sections(doc: fitz.Document) -> list:
    """Returns TOC section titles for section-detection on each page."""
    toc = doc.get_toc()
    return [entry[1] for entry in toc] if toc else []


def detect_page_section(page_text: str, toc_sections: list) -> str:
    """
    Tries to match the page's content against known TOC section names.
    Falls back to the first heading-like line.
    """
    text_lower = page_text.lower()
    for section in toc_sections:
        if section.lower()[:30] in text_lower:
            return section
    return extract_section_title(page_text)


# ---------------------------------------------------------------------------
# Core per-PDF extractor
# ---------------------------------------------------------------------------

def extract_ericsson_pdf(pdf_path, airtel_lookup: set[str]) -> list:
    """
    Extracts one Ericsson PDF into per-page chunks.

    Model resolution order
    ----------------------
    1. Filename  (primary — most reliable, always present)
    2. TOC       (fallback when filename is too generic)

    airtel_bought is determined purely by presence in the lookup dict.
    No FTB / LTB data is stored.
    """
    pdf_path = Path(pdf_path)
    doc = fitz.open(str(pdf_path))
    toc_sections = extract_toc_sections(doc)

    # ── Model Resolution ────────────────────────────────────────────────────
    model = extract_model_from_filename(pdf_path.name)

    # If the filename gave us something too short / empty, fall back to TOC
    if not model or len(model) < 3:
        model = extract_model_from_toc(doc) or "UNKNOWN"

    # airtel_bought: True if the model exists in the Excel-derived lookup
    airtel_bought = any(model.lower() in cell for cell in airtel_lookup)
    # ───────────────────────────────────────────────────────────────────────

    chunks = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        raw_text = page.get_text("text")
        if not isinstance(raw_text, str):
            raw_text = str(raw_text)

        cleaned = clean_text(raw_text)
        if len(cleaned) < 50:
            continue

        section = detect_page_section(cleaned, toc_sections)

        chunk = {
            "chunk_id":    f"ericsson_{model.replace(' ', '_').lower()}_p{page_num + 1}",
            "vendor":      "Ericsson",
            "model":       model,
            "source_file": pdf_path.name,
            "page_number": page_num + 1,
            "section":     section,
            "text":        cleaned,
            "airtel_bought": airtel_bought,
        }
        chunks.append(chunk)

    doc.close()
    return chunks


def extract_all_ericsson_pdfs(
    ericsson_folder: str,
    airtel_lookup: set[str],
    output_jsonl: str
) -> dict:
    """
    Processes all PDFs in the Ericsson folder and appends chunks to output_jsonl.

    airtel_lookup: set of normalised model names present in the Excel DB.
                   Built by build_golden_schema_regex() in extract_pipeline.py.
    """
    folder = Path(ericsson_folder)
    pdf_files = sorted(folder.glob("*.pdf"))

    total_chunks = 0
    total_pdfs   = 0
    errors        = []

    with open(output_jsonl, "a", encoding="utf-8") as f:
        for pdf_file in pdf_files:
            try:
                chunks = extract_ericsson_pdf(str(pdf_file), airtel_lookup)

                for chunk in chunks:
                    f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

                total_chunks += len(chunks)
                total_pdfs   += 1
                actual_model  = chunks[0]["model"] if chunks else "N/A"
                bought_flag   = chunks[0]["airtel_bought"] if chunks else False
                print(f"  ✓ {pdf_file.name} → {len(chunks)} chunks "
                      f"(model: {actual_model}, airtel_bought: {bought_flag})")

            except Exception as e:
                errors.append({"file": pdf_file.name, "error": str(e)})
                print(f"  ✗ {pdf_file.name} → ERROR: {e}")

    return {
        "vendor":         "Ericsson",
        "pdfs_processed": total_pdfs,
        "total_chunks":   total_chunks,
        "errors":         errors,
    }