import fitz
import os
import streamlit as st

from extract_pipeline import ERICSSON_DIR, NOKIA_PDF


def resolve_pdf_path(filename: str):
    if filename == os.path.basename(NOKIA_PDF):
        return NOKIA_PDF

    potential_ericsson_path = os.path.join(ERICSSON_DIR, filename)
    if os.path.exists(potential_ericsson_path):
        return potential_ericsson_path

    return None


@st.cache_data(max_entries=100)
def get_pdf_page_count(pdf_path: str) -> int:
    try:
        doc = fitz.open(pdf_path)
        count = len(doc)
        doc.close()
        return count
    except Exception as e:
        print(f"Error reading page count for {pdf_path}: {e}")
        return 0


@st.cache_data(max_entries=200)
def render_pdf_page_as_image(pdf_path: str, page_num: int, dpi: int = 150):
    try:
        doc = fitz.open(pdf_path)
        page = doc.load_page(page_num - 1)
        pix = page.get_pixmap(dpi=dpi)
        img = pix.tobytes("png")
        doc.close()
        return img
    except Exception as e:
        print(f"Error rendering PDF {pdf_path} page {page_num}: {e}")
        return None


def build_display_pages(res: dict, pdf_path: str) -> list[int]:
    total_pages = get_pdf_page_count(pdf_path)
    if total_pages <= 0:
        return []

    if res.get("vendor") == "Nokia":
        all_chunks = res.get("all_chunks", [])
        starts = sorted({
            int(c["section_start_page"])
            for c in all_chunks
            if c.get("section_start_page")
        })
        ends = sorted({
            int(c["section_end_page"])
            for c in all_chunks
            if c.get("section_end_page")
        })

        if starts and ends:
            start_page = max(1, starts[0])
            end_page = min(total_pages, ends[-1])
            if start_page <= end_page:
                return list(range(start_page, end_page + 1))

        return []

    return list(range(1, total_pages + 1))