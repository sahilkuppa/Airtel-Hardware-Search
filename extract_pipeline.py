"""
Phase 1: RAG Pipeline — PDF & Excel Data Extraction to JSONL + SQLite
======================================================================

Outputs
-------
  outputs/radio_chunks.jsonl      → All PDF text chunks (Nokia + Ericsson)
  outputs/radio_specs.db          → SQLite with structured specs from Excel
  outputs/extraction_report.json  → Full summary report

airtel_bought logic
-------------------
  A model is considered bought by Airtel if and only if its RRU name
  appears in the Excel database.  No FTB / LTB columns are used.

Usage
-----
  python extract_pipeline.py
  (edit the path constants at the top of main() as needed)
"""

import json
import sqlite3
import re
from pathlib import Path
from datetime import datetime

from excel_extract       import excel_to_sqlite, sanitize_col
from ericssonPdfExtract  import extract_all_ericsson_pdfs
from nokiaPdfExtract     import extract_nokia_pdf

    # ── Configure paths ───────────────────────────────────────────────────────
NOKIA_PDF     = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\data\Nokia\Nokia_AirScale_Radio_Description.pdf"
ERICSSON_DIR  = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\data\Ericsson\Product Description"
EXCEL_PATH    = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\data\rrus_data_combined.xlsx"
OUTPUT_DIR    = r"C:\Users\A1QC4LXT\OneDrive - Airtelworld\SAHILKUPPA_Shared\RAG_yt\ahemv2\outputs"
    # ─────────────────────────────────────────────────────────────────────────

# ─── Helpers ──────────────────────────────────────────────────────────────────

def build_airtel_lookup(db_path: str) -> set:
    """
    Returns a set of normalised (lowercase) RRU model names that exist in
    the Excel database.  Presence in this set ↔ airtel_bought = True.

    One model may have multiple rows (different output-power configs); that
    doesn't matter — any row means the model is in the Airtel portfolio.
    """
    conn = sqlite3.connect(db_path)
    cur  = conn.execute("SELECT rru_name FROM radio_specs")
    keys = {str(row[0]).strip().lower() for row in cur if row[0]}
    conn.close()
    return keys


def build_golden_schema_regex(db_path: str):
    """
    Builds:
      • airtel_lookup  – set of normalised model names (presence = bought)
      • golden_regex   – compiled OR-regex of all known RRU names, sorted
                         longest-first to prevent partial matches
                         (e.g. "AIR 3219 B41K" matched before "3219")

    The regex is used only by Ericsson extraction as a last-resort page-
    level scan; primary model resolution uses the filename.
    """
    conn          = sqlite3.connect(db_path)
    cur           = conn.execute("SELECT rru_name FROM radio_specs")
    master_models = {str(row[0]).strip() for row in cur if row[0]}
    conn.close()

    airtel_lookup = {m.lower() for m in master_models}

    # Longest first → prevents "4418" matching before "Radio 4418"
    sorted_models = sorted(master_models, key=len, reverse=True)
    regex_str     = r'\b(' + '|'.join(re.escape(m) for m in sorted_models) + r')\b'
    golden_regex  = re.compile(regex_str, re.IGNORECASE)

    return airtel_lookup, golden_regex


def clear_jsonl(path: str):
    """Truncate the output JSONL file before appending."""
    open(path, "w").close()


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():

    output_dir = Path(OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    db_path     = str(output_dir / "radio_specs.db")
    jsonl_path  = str(output_dir / "radio_chunks.jsonl")
    report_path = str(output_dir / "extraction_report.json")

    report = {
        "run_timestamp": datetime.now().isoformat(),
        "inputs": {
            "nokia_pdf":    NOKIA_PDF,
            "ericsson_dir": ERICSSON_DIR,
            "excel":        EXCEL_PATH,
        },
        "steps": {}
    }

    # ── Step 1: Excel → SQLite ────────────────────────────────────────────────
    print("\n[Step 1] Processing Excel → SQLite...")
    excel_report = excel_to_sqlite(EXCEL_PATH, db_path)
    report["steps"]["excel_to_sqlite"] = excel_report
    print(f"  ✓ {excel_report['total_rows']} rows → {db_path}")
    print(f"    Nokia: {excel_report['nokia_rows']} | Ericsson: {excel_report['ericsson_rows']}")

    # ── Step 2: Build Airtel lookup & golden regex from SQLite ────────────────
    print("\n[Step 2] Building Airtel lookup & golden regex...")
    airtel_lookup, golden_regex = build_golden_schema_regex(db_path)
    print(f"  ✓ {len(airtel_lookup)} unique model keys in lookup")

    # ── Step 3: Ericsson PDFs → JSONL ─────────────────────────────────────────
    print("\n[Step 3] Processing Ericsson PDFs...")
    clear_jsonl(jsonl_path)
    ericsson_report = extract_all_ericsson_pdfs(
        ERICSSON_DIR, airtel_lookup, jsonl_path
    )
    report["steps"]["ericsson_extraction"] = ericsson_report
    print(f"  ✓ {ericsson_report['pdfs_processed']} PDFs → {ericsson_report['total_chunks']} chunks")
    if ericsson_report["errors"]:
        print(f"  ⚠ {len(ericsson_report['errors'])} errors — see report")

    # ── Step 4: Nokia PDF → JSONL ──────────────────────────────────────────────
    print("\n[Step 4] Processing Nokia PDF...")
    nokia_report = extract_nokia_pdf(NOKIA_PDF, airtel_lookup, jsonl_path)
    report["steps"]["nokia_extraction"] = nokia_report
    print(f"  ✓ {nokia_report['sections_found']} radio sections → {nokia_report['total_chunks']} chunks")
    if nokia_report["errors"]:
        print(f"  ⚠ {len(nokia_report['errors'])} errors — see report")

    # ── Step 5: Count total JSONL lines ───────────────────────────────────────
    with open(jsonl_path, "r", encoding="utf-8") as f:
        total_lines = sum(1 for _ in f)
    report["total_chunks_written"] = total_lines

    # ── Step 6: Write summary report ──────────────────────────────────────────
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}")
    print(f"  Phase 1 Complete!")
    print(f"  Chunks written : {total_lines} → {jsonl_path}")
    print(f"  SQLite DB      : {db_path}")
    print(f"  Report         : {report_path}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
