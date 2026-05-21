import fitz  # PyMuPDF
import json
import re
from pathlib import Path
from utils.text_clean import clean_text

NOKIA_SECTION_PATTERN = re.compile(
    r"(\d+\.\d+[\.\d]*)\s+(.+?)\(([A-Z]{3,6}(?:\s?[A-Z0-9]+)?)\)",
    re.MULTILINE
)


def find_nokia_radio_sections(doc: fitz.Document) -> list:
    """
    Extracts per-radio page ranges from the Nokia PDF Table of Contents.

    Strategy
    --------
    1. Collect ALL numbered TOC headings as page boundaries.
    2. Assign end_page = next heading's start_page - 1.
    3. Keep only headings that carry a parenthetical model code — these
       are the actual radio-unit sections.

    Returns list of dicts:
        {
            "model":          "ARGA",
            "full_name":      "7.1.1 AirScale RFM 6T6R B1/n1 480W (ARGA)",
            "section_number": "7.1.1",
            "start_page":     95,   # 1-indexed
            "end_page":       102,  # 1-indexed inclusive
        }
    """
    toc = doc.get_toc()  # [[level, title, page], …]

    # ── Step 1: collect ALL numbered headings as raw boundaries ─────────────
    raw_boundaries = []
    for level, title, page in toc:
        section_match = re.match(r"^([\d\.]+)", title)
        if not section_match:
            continue  # skip non-numbered entries (Index, Appendix, etc.)

        model_match = re.search(r"\(([A-Z]{3,6}[A-Z0-9/]*)\)", title)
        model_code  = model_match.group(1) if model_match else None

        raw_boundaries.append({
            "section_number": section_match.group(1),
            "title":  title.strip(),
            "page":   page,
            "model":  model_code,
            "level":  level,
        })

    # ── Step 2: compute end_page from ALL boundaries ─────────────────────────
    for i in range(len(raw_boundaries) - 1):
        raw_boundaries[i]["end_page"] = raw_boundaries[i + 1]["page"] - 1
    if raw_boundaries:
        raw_boundaries[-1]["end_page"] = len(doc)

    # ── Step 3: keep only sections that have a radio model code ──────────────
    sections = []
    for b in raw_boundaries:
        if b["model"] is None:
            continue
        sections.append({
            "model":          b["model"],
            "full_name":      b["title"],
            "section_number": b["section_number"],
            "start_page":     b["page"],
            "end_page":       b["end_page"],
        })

    return sections


def extract_nokia_pdf(pdf_path, airtel_lookup: set[str], output_jsonl: str) -> dict:
    """
    Extracts the Nokia multi-radio PDF into per-radio, per-page chunks.

    Nokia structure: one large PDF, radios separated by numbered section headers.
    Each radio gets one chunk per page that falls within its section.

    airtel_bought is determined purely by presence of the model code in the
    Excel-derived lookup dict.  No FTB / LTB data is stored.
    """
    pdf_path = Path(pdf_path)
    doc      = fitz.open(str(pdf_path))

    sections = find_nokia_radio_sections(doc)
    print(f"  Found {len(sections)} Nokia radio sections in {pdf_path.name}")

    total_chunks = 0
    errors: list = []

    with open(output_jsonl, "a", encoding="utf-8") as f:
        for section in sections:
            model  = section["model"]
            start  = section["start_page"] - 1   
            end    = section["end_page"]        

            # airtel_bought: True only if model exists in the Excel DB
            airtel_bought = any(model.lower() in cell for cell in airtel_lookup)

            for page_idx in range(start, end):
                if page_idx >= len(doc):
                    break

                page     = doc[page_idx]
                raw_text = page.get_text("text")
                if not isinstance(raw_text, str):
                    raw_text = str(raw_text)

                cleaned = clean_text(raw_text)
                if len(cleaned) < 30:
                    continue 

                chunk = {
                    "chunk_id":              f"nokia_{model.lower()}_p{page_idx + 1}",
                    "vendor":                "Nokia",
                    "model":                 model,
                    "full_name":             section["full_name"],
                    "section_number":        section["section_number"],
                    "source_file":           pdf_path.name,
                    "page_number":           page_idx + 1,
                    "section_start_page":    section["start_page"], 
                    "section_end_page":      end,
                    "total_pages_in_section": end - start,
                    "section":               section["full_name"],
                    "text":                  cleaned,
                    "has_images":            len(page.get_images()) > 0,
                    "image_count":           len(page.get_images()),
                    "airtel_bought":         airtel_bought,
                }

                f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
                total_chunks += 1

    doc.close()

    return {
        "vendor":         "Nokia",
        "source_file":    pdf_path.name,
        "sections_found": len(sections),
        "total_chunks":   total_chunks,
        "errors":         errors,
        "section_list": [
            {
                "model":     s["model"],
                "full_name": s["full_name"],
                "pages":     f"{s['start_page']}–{s['end_page']}",
            }
            for s in sections
        ],
    }