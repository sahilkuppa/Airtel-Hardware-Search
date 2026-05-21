# import os
# import streamlit as st
# from utils.render_helper import (
#     render_pdf_page_as_image,
#     resolve_pdf_path,
#     build_display_pages,
# )

# from retrieval_pipeline import (
#     retrieve_models,
#     airtel_only_filter,
#     vendor_filter,
#     airtel_vendor_filter
# )

# # --- Configuration & Paths ---
# CHROMA_DIR = os.path.join("outputs", "chromadb")
# DB_PATH = os.path.join("outputs", "radio_specs.db")

# st.set_page_config(
#     page_title="Airtel Radio Hardware Search",
#     page_icon="📡",
#     layout="wide"   # wide gives room for side-by-side card design
# )

# # ── Airtel dark red/black theme ──────────────────────────────────────────────
# st.markdown("""
# <style>
# @import url('https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600;700&family=Barlow+Condensed:wght@600;700&display=swap');

# :root {
#     --airtel-red:     #E40000;
#     --airtel-crimson: #B00000;
#     --bg-base:        #0D0D0D;
#     --bg-card:        #161616;
#     --bg-raised:      #1C1C1C;
#     --border:         #2A2A2A;
#     --border-red:     #3D0000;
#     --text-primary:   #F0F0F0;
#     --text-muted:     #888888;
# }

# html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
#     background-color: var(--bg-base) !important;
#     color: var(--text-primary) !important;
#     font-family: 'Barlow', sans-serif !important;
# }
# [data-testid="stMainBlockContainer"] { padding-top: 1.5rem !important; }

# [data-testid="stSidebar"] {
#     background-color: var(--bg-raised) !important;
#     border-right: 1px solid var(--border) !important;
# }
# [data-testid="stSidebar"] * { color: var(--text-primary) !important; }
# [data-testid="stSidebar"] .stMarkdown p {
#     color: var(--text-muted) !important;
#     font-size: 0.82rem;
#     letter-spacing: 0.03em;
#     text-transform: uppercase;
# }
# [data-testid="stSidebar"] h1 {
#     font-family: 'Barlow Condensed', sans-serif !important;
#     color: var(--airtel-red) !important;
#     font-size: 1.4rem !important;
#     letter-spacing: 0.08em;
#     text-transform: uppercase;
#     border-bottom: 1px solid var(--border-red);
#     padding-bottom: 0.5rem;
#     margin-bottom: 1rem !important;
# }

# [data-testid="stSlider"] [data-baseweb="slider"] [role="slider"] {
#     background-color: var(--airtel-red) !important;
#     border-color: var(--airtel-red) !important;
# }
# [data-testid="stSlider"] [data-baseweb="slider"] div[class*="Track"] {
#     background-color: var(--airtel-red) !important;
# }

# h1 {
#     font-family: 'Barlow Condensed', sans-serif !important;
#     font-size: 2.2rem !important;
#     font-weight: 700 !important;
#     letter-spacing: 0.06em;
#     color: var(--text-primary) !important;
#     text-transform: uppercase;
# }
# h2, h3 {
#     font-family: 'Barlow Condensed', sans-serif !important;
#     font-weight: 600 !important;
#     color: var(--text-primary) !important;
#     letter-spacing: 0.04em;
#     border-left: 3px solid var(--airtel-red);
#     padding-left: 0.6rem;
#     margin-top: 0.2rem !important;
#     margin-bottom: 0.3rem !important;
# }

# [data-testid="stChatInput"] textarea {
#     background-color: var(--bg-raised) !important;
#     color: var(--text-primary) !important;
#     border: 1px solid var(--border) !important;
#     border-radius: 6px !important;
#     font-family: 'Barlow', sans-serif !important;
# }
# [data-testid="stChatInput"] textarea:focus {
#     border-color: var(--airtel-red) !important;
#     box-shadow: 0 0 0 2px rgba(228,0,0,0.2) !important;
# }
# [data-testid="stChatInput"] button {
#     background-color: var(--airtel-red) !important;
#     border-radius: 6px !important;
# }

# [data-testid="stColumn"] code, [data-testid="stMarkdownContainer"] code {
#     background-color: var(--bg-raised) !important;
#     color: var(--airtel-red) !important;
#     border: 1px solid var(--border-red) !important;
#     padding: 1px 5px;
#     border-radius: 4px;
#     font-size: 0.82rem;
# }

# [data-testid="stExpander"] {
#     background-color: var(--bg-card) !important;
#     border: 1px solid var(--border) !important;
#     border-radius: 6px !important;
# }
# [data-testid="stExpander"]:hover { border-color: var(--border-red) !important; }
# [data-testid="stExpander"] summary {
#     color: var(--text-muted) !important;
#     font-size: 0.88rem;
#     font-family: 'Barlow', sans-serif !important;
# }
# [data-testid="stExpander"] summary:hover { color: var(--airtel-red) !important; }
# [data-testid="stExpander"] summary svg { fill: var(--airtel-red) !important; }

# [data-testid="stAlertContainer"][data-baseweb="notification"] {
#     background-color: var(--bg-raised) !important;
#     border-left: 3px solid var(--airtel-red) !important;
#     border-radius: 0 6px 6px 0 !important;
#     color: var(--text-primary) !important;
# }
# [data-testid="stAlertContainer"] * { color: var(--text-primary) !important; }
# [data-testid="stAlertContainer"][kind="warning"] {
#     background-color: #1A1200 !important;
#     border-left: 3px solid #F59E0B !important;
# }
# [data-testid="stAlertContainer"][kind="error"] {
#     background-color: #1A0000 !important;
#     border-left: 3px solid var(--airtel-red) !important;
# }

# hr { border-color: var(--border) !important; margin: 1.2rem 0 !important; }

# .page-header-matched {
#     font-weight: 600;
#     color: var(--airtel-red);
#     font-family: 'Barlow Condensed', sans-serif;
#     font-size: 1rem;
#     letter-spacing: 0.04em;
# }
# .page-header-all {
#     font-weight: 500;
#     color: var(--text-muted);
#     font-family: 'Barlow Condensed', sans-serif;
#     font-size: 0.95rem;
# }
# .similarity-badge {
#     display: inline-block;
#     background: var(--border-red);
#     color: var(--airtel-red);
#     border: 1px solid var(--airtel-red);
#     border-radius: 3px;
#     padding: 1px 6px;
#     font-size: 0.75rem;
#     font-weight: 700;
#     letter-spacing: 0.05em;
#     margin-left: 6px;
# }
# .excel-only-badge {
#     display: inline-block;
#     background: var(--border-red);
#     color: var(--airtel-red);
#     border: 1px solid var(--airtel-red);
#     border-radius: 4px;
#     padding: 2px 8px;
#     font-size: 0.78rem;
#     font-weight: 600;
#     letter-spacing: 0.06em;
#     text-transform: uppercase;
# }
# ::-webkit-scrollbar { width: 6px; }
# ::-webkit-scrollbar-track { background: var(--bg-base); }
# ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
# ::-webkit-scrollbar-thumb:hover { background: var(--airtel-red); }
# </style>
# """, unsafe_allow_html=True)

# # --- Sidebar ---
# st.sidebar.title("Controls & Filters")
# st.sidebar.markdown("Refine your hardware search:")

# vendor_choice  = st.sidebar.selectbox("Vendor", ["All", "Ericsson", "Nokia"])
# airtel_only    = st.sidebar.checkbox("Airtel-bought Only", value=False)
# top_n          = st.sidebar.slider("Results to Show", min_value=1, max_value=20, value=10)
# show_all_pages = st.sidebar.checkbox("Show All Pages (not just matched)", value=True)

# where_filter = None
# if vendor_choice != "All" and airtel_only:
#     where_filter = airtel_vendor_filter(vendor_choice)
# elif vendor_choice != "All":
#     where_filter = vendor_filter(vendor_choice)
# elif airtel_only:
#     where_filter = airtel_only_filter()

# # --- Main UI ---
# st.title("📡 Airtel Radio Hardware Search")
# st.markdown(
#     "<p style='color:#888;font-size:0.9rem;margin-top:-0.8rem;margin-bottom:1.2rem;'>"
#     "Query Nokia & Ericsson product description PDFs and specs.</p>",
#     unsafe_allow_html=True
# )

# query = st.chat_input("e.g., maximum output power and frequency band for AIR 3219")

# if query:
#     st.write(f"**Search Results for:** *{query}*")

#     with st.spinner("Searching database..."):
#         try:
#             results = retrieve_models(
#                 query=query,
#                 chroma_dir=CHROMA_DIR,
#                 db_path=DB_PATH,
#                 top_k_chunks=60,
#                 top_n_models=top_n,
#                 filters=where_filter # type: ignore
#             )

#             if not results:
#                 st.warning("No matching hardware models found for this query/filter combination.")
#             else:
#                 for res in results:
#                     vendor_badge = "🔵 Ericsson" if res["vendor"] == "Ericsson" else "🟢 Nokia"
#                     airtel_badge = "✅ Airtel Bought" if res["airtel_bought"] else "❌ Not Bought"

#                     header_title = f"{vendor_badge} | {res['model']}"
#                     if res.get("full_name"):
#                         header_title += f" — *{res['full_name']}*"

#                     score_display = (
#                         f"`{res['top_score']:.4f}`"
#                         if res.get("top_score") is not None
#                         else "`N/A`"
#                     )

#                     # ── Layout: model info LEFT, page expander RIGHT ───────────
#                     # col_info (ratio 3) holds the heading + metadata row.
#                     # col_pages (ratio 2) holds the expander flush to the right,
#                     # vertically aligned with the heading since both are in the
#                     # same st.columns row.
#                     col_info, col_pages = st.columns([3, 2], gap="medium")

#                     with col_info:
#                         st.subheader(header_title)
#                         meta_cols = st.columns(3)
#                         meta_cols[0].markdown(f"**Score:** {score_display}")
#                         meta_cols[1].markdown(f"**Status:** {airtel_badge}")
#                         meta_cols[2].markdown(f"**Source:** `{res['source_file']}`")

#                     with col_pages:
#                         # ── Excel-only fallback card ──────────────────────────
#                         if not res.get("matched_chunks") and res.get("excel_rows"):
#                             st.markdown(
#                                 '<span class="excel-only-badge">📊 Excel DB — No PDF</span>',
#                                 unsafe_allow_html=True
#                             )
#                             with st.expander("📋 View Spec Sheet"):
#                                 # Add scrollable container
#                                 with st.container(height=300, border=False):
#                                     for row in res["excel_rows"]:
#                                         clean_row = {
#                                             k: v for k, v in row.items()
#                                             if v not in (None, "", "None") and k != "row_id"
#                                         }
#                                         for field, value in clean_row.items():
#                                             st.markdown(
#                                                 f"**{field.replace('_', ' ').title()}:** `{value}`"
#                                             )

#                         else:
#                             # ── Choose which chunks to display ────────────────
#                             # show_all_pages=True  → use all_chunks (every indexed page
#                             #                        with its extracted text, from the
#                             #                        collection.get() call that now
#                             #                        includes "documents")
#                             # show_all_pages=False → use matched_chunks only (semantically
#                             #                        retrieved pages for this query)
#                             # chunks_to_show = (
#                             #     res.get("all_chunks") or res["matched_chunks"]
#                             #     if show_all_pages
#                             #     else res["matched_chunks"]
#                             # )

#                             # matched_pages_set = {c["page"] for c in res["matched_chunks"]}
#                             # n_matched = len(res["matched_chunks"])
#                             # n_total   = len(chunks_to_show)

#                             # expander_label = (
#                             #     f"📄 Pages {res['page_range']}  "
#                             #     f"({n_matched} matched / {n_total} total)"
#                             # )

#                             # with st.expander(expander_label):
#                             #     for chunk in chunks_to_show:
#                             #         is_match = chunk["page"] in matched_pages_set

#                             #         if is_match:
#                             #             # Highlighted header for semantically matched pages
#                             #             st.markdown(
#                             #                 f'<span class="page-header-matched">Page {chunk["page"]}</span>'
#                             #                 f'<span class="similarity-badge">sim {chunk["score"]:.4f}</span>',
#                             #                 unsafe_allow_html=True
#                             #             )
#                             #             st.info(chunk["text"])
#                             #         else:
#                             #             # Muted header for non-matched (all-pages mode)
#                             #             st.markdown(
#                             #                 f'<span class="page-header-all">Page {chunk["page"]}</span>',
#                             #                 unsafe_allow_html=True
#                             #             )
#                             #             st.text(chunk["text"])

#                             #         st.markdown(
#                             #             "<hr style='border-color:#2A2A2A;margin:6px 0;'>",
#                             #             unsafe_allow_html=True
#                             #         )
#                             matched_pages_set = {c["page"] for c in res["matched_chunks"]}
#                             matched_text_by_page = {c["page"]: c for c in res["matched_chunks"]}

#                             pdf_path = resolve_pdf_path(res["source_file"])

#                             if not pdf_path:
#                                 st.error(f"Could not locate source PDF for {res['source_file']}")
#                             else:
#                                 display_pages = res.get("relevant_pages") or build_display_pages(res, pdf_path)
#                                 matched_pages_set = {c["page"] for c in res["matched_chunks"]}
#                                 matched_text_by_page = {c["page"]: c for c in res["matched_chunks"]}

#                                 n_matched = len(matched_pages_set)
#                                 n_total = len(display_pages)
#                                 expander_label = f"📄 Pages {res['page_range']} ({n_matched} matched / {n_total} total)"

#                                 with st.expander(expander_label):
#                                     for page_num in display_pages:
#                                         is_match = page_num in matched_pages_set

#                                         if is_match:
#                                             score = matched_text_by_page[page_num]["score"]
#                                             st.markdown(f"### Page {page_num} — semantic match ({score:.4f})")
#                                         else:
#                                             st.markdown(f"### Page {page_num}")

#                                         page_img = render_pdf_page_as_image(pdf_path, page_num, dpi=150)
#                                         if page_img:
#                                             st.image(page_img, use_container_width=True)
#                                         else:
#                                             st.warning(f"Could not render page {page_num}")

#                                         if is_match:
#                                             st.info(matched_text_by_page[page_num]["text"])

#                                         st.markdown("---")

#                                     st.divider()

#         except Exception as e:
#             st.error(f"Error executing search: {e}")


import os
import streamlit as st
from utils.render_helper import (
    render_pdf_page_as_image,
    resolve_pdf_path,
    build_display_pages,
)

from retrieval_pipeline import (
    retrieve_models,
    airtel_only_filter,
    vendor_filter,
    airtel_vendor_filter
)

# --- Configuration & Paths ---
CHROMA_DIR = os.path.join("outputs", "chromadb")
DB_PATH = os.path.join("outputs", "radio_specs.db")

st.set_page_config(
    page_title="Airtel Radio Hardware Search",
    page_icon="📡",
    layout="wide"   # wide gives room for side-by-side card design
)

# ── PREMIUM AIRTEL UI THEME ──────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow:wght@300;400;500;600;700&family=Barlow+Condensed:wght@500;600;700&display=swap');

:root {
    --airtel-red:     #FF0000;
    --airtel-dark:    #B30000;
    --airtel-grad:    linear-gradient(135deg, #FF0000 0%, #B30000 100%);
    --bg-base:        #080808; /* Deeper, richer black */
    --bg-card:        #121212;
    --bg-raised:      #1A1A1A;
    --border-soft:    rgba(255, 255, 255, 0.08);
    --border-red:     rgba(255, 0, 0, 0.3);
    --text-primary:   #F5F5F5;
    --text-muted:     #9E9E9E;
    --shadow-glow:    0 0 15px rgba(255, 0, 0, 0.15);
}

/* Base App Overrides */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background-color: var(--bg-base) !important;
    color: var(--text-primary) !important;
    font-family: 'Barlow', sans-serif !important;
}

[data-testid="stMainBlockContainer"] { 
    padding-top: 2rem !important; 
    max-width: 1400px;
}

/* Sidebar Styling */
[data-testid="stSidebar"] {
    background-color: var(--bg-card) !important;
    border-right: 1px solid var(--border-soft) !important;
    box-shadow: 5px 0 15px rgba(0,0,0,0.5);
}
[data-testid="stSidebar"] * { color: var(--text-primary) !important; }
[data-testid="stSidebar"] .stMarkdown p {
    color: var(--text-muted) !important;
    font-size: 0.85rem;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    font-weight: 500;
}
[data-testid="stSidebar"] h1 {
    font-family: 'Barlow Condensed', sans-serif !important;
    background: var(--airtel-grad);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 1.6rem !important;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    border-bottom: 1px solid var(--border-red);
    padding-bottom: 0.8rem;
    margin-bottom: 1.5rem !important;
}

/* Sliders */
[data-testid="stSlider"] [data-baseweb="slider"] [role="slider"] {
    background-color: #fff !important;
    border: 2px solid var(--airtel-red) !important;
    box-shadow: var(--shadow-glow);
}
[data-testid="stSlider"] [data-baseweb="slider"] div[class*="Track"] {
    background: var(--airtel-grad) !important;
}

/* Typography Headings */
h1 {
    font-family: 'Barlow Condensed', sans-serif !important;
    font-size: 2.6rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em;
    background: var(--airtel-grad);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-transform: uppercase;
    margin-bottom: 0.5rem !important;
}
h2, h3 {
    font-family: 'Barlow', sans-serif !important;
    font-weight: 600 !important;
    color: var(--text-primary) !important;
    letter-spacing: 0.02em;
    border-left: 4px solid var(--airtel-red);
    padding-left: 0.8rem;
    margin-top: 0.5rem !important;
    margin-bottom: 0.5rem !important;
    background: linear-gradient(90deg, rgba(255,0,0,0.05) 0%, transparent 100%);
    padding-top: 2px;
    padding-bottom: 2px;
}

/* Chat Input styling */
[data-testid="stChatInput"] {
    padding-bottom: 1rem;
}
[data-testid="stChatInput"] textarea {
    background-color: var(--bg-raised) !important;
    color: #fff !important;
    border: 1px solid var(--border-soft) !important;
    border-radius: 12px !important;
    font-family: 'Barlow', sans-serif !important;
    font-size: 1rem;
    padding: 14px !important;
    transition: all 0.3s ease;
}
[data-testid="stChatInput"] textarea:focus {
    border-color: var(--airtel-red) !important;
    box-shadow: 0 0 0 3px rgba(255,0,0,0.15) !important;
    background-color: var(--bg-card) !important;
}
[data-testid="stChatInput"] button {
    background: var(--airtel-grad) !important;
    border-radius: 8px !important;
    transition: transform 0.2s;
}
[data-testid="stChatInput"] button:hover {
    transform: scale(1.05);
}

/* Inline Code Blocks */
[data-testid="stColumn"] code, [data-testid="stMarkdownContainer"] code {
    background-color: rgba(255, 0, 0, 0.08) !important;
    color: #FF4D4D !important;
    border: 1px solid rgba(255, 0, 0, 0.2) !important;
    padding: 2px 6px;
    border-radius: 6px;
    font-size: 0.85rem;
    font-weight: 500;
}

/* Premium Expander Cards */
[data-testid="stExpander"] {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border-soft) !important;
    border-radius: 10px !important;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    overflow: hidden;
}
[data-testid="stExpander"]:hover { 
    border-color: var(--border-red) !important; 
    box-shadow: 0 8px 15px rgba(255,0,0,0.08);
    transform: translateY(-2px);
}
[data-testid="stExpander"] summary {
    background-color: var(--bg-raised);
    padding: 0.8rem 1rem !important;
    color: var(--text-primary) !important;
    font-size: 0.95rem;
    font-weight: 500;
    font-family: 'Barlow', sans-serif !important;
    border-bottom: 1px solid transparent;
}
[data-testid="stExpander"][open] summary {
    border-bottom: 1px solid var(--border-soft);
}
[data-testid="stExpander"] summary:hover { 
    color: var(--airtel-red) !important; 
}
[data-testid="stExpander"] summary svg { fill: var(--airtel-red) !important; }

/* Alerts and Notifications */
[data-testid="stAlertContainer"][data-baseweb="notification"] {
    background: linear-gradient(90deg, var(--bg-raised), var(--bg-card)) !important;
    border: 1px solid var(--border-soft) !important;
    border-left: 4px solid var(--airtel-red) !important;
    border-radius: 8px !important;
    color: var(--text-primary) !important;
    box-shadow: 0 4px 6px rgba(0,0,0,0.2);
}
/* Info notification specifically */
[data-testid="stAlertContainer"][kind="info"] {
    border-left: 4px solid #3B82F6 !important;
    background: linear-gradient(90deg, rgba(59, 130, 246, 0.05), var(--bg-card)) !important;
}

/* Elegant Dividers */
hr { 
    border: none !important;
    height: 1px;
    background: linear-gradient(to right, transparent, var(--border-soft), var(--airtel-red), var(--border-soft), transparent) !important;
    opacity: 0.5;
    margin: 2rem 0 !important; 
}
[data-testid="stDivider"] {
    border-bottom: none !important;
}

/* Custom Badges */
.page-header-matched {
    font-weight: 600;
    color: #FF4D4D;
    font-family: 'Barlow', sans-serif;
    font-size: 1.05rem;
    letter-spacing: 0.02em;
}
.page-header-all {
    font-weight: 500;
    color: var(--text-muted);
    font-family: 'Barlow', sans-serif;
    font-size: 0.95rem;
}
.similarity-badge {
    display: inline-block;
    background: rgba(255, 0, 0, 0.1);
    color: #FF4D4D;
    border: 1px solid rgba(255, 0, 0, 0.3);
    border-radius: 20px; /* Pill shape */
    padding: 2px 10px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    margin-left: 8px;
    vertical-align: middle;
}
.excel-only-badge {
    display: inline-block;
    background: rgba(255, 0, 0, 0.05);
    color: #FF4D4D;
    border: 1px solid rgba(255, 0, 0, 0.4);
    border-radius: 6px;
    padding: 4px 12px;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    box-shadow: var(--shadow-glow);
    margin-bottom: 10px;
}

/* Sleek Scrollbar */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: var(--bg-base); }
::-webkit-scrollbar-thumb { 
    background: var(--border-soft); 
    border-radius: 10px; 
    border: 2px solid var(--bg-base);
}
::-webkit-scrollbar-thumb:hover { background: var(--airtel-red); }
</style>
""", unsafe_allow_html=True)

# --- Sidebar ---
st.sidebar.title("Controls & Filters")
st.sidebar.markdown("Refine your hardware search:")

vendor_choice  = st.sidebar.selectbox("Vendor", ["All", "Ericsson", "Nokia"])
airtel_only    = st.sidebar.checkbox("Airtel-bought Only", value=False)
top_n          = st.sidebar.slider("Results to Show", min_value=1, max_value=20, value=10)
show_all_pages = st.sidebar.checkbox("Show All Pages (not just matched)", value=True)

where_filter = None
if vendor_choice != "All" and airtel_only:
    where_filter = airtel_vendor_filter(vendor_choice)
elif vendor_choice != "All":
    where_filter = vendor_filter(vendor_choice)
elif airtel_only:
    where_filter = airtel_only_filter()

# --- Main UI ---
st.title("📡 Airtel Radio Hardware Search")
st.markdown(
    "<p style='color:#9E9E9E; font-size:1.05rem; font-weight:400; margin-top:-1rem; margin-bottom:2rem;'>"
    "Query Nokia & Ericsson product description PDFs and specs.</p>",
    unsafe_allow_html=True
)

query = st.chat_input("e.g., maximum output power and frequency band for AIR 3219")

if query:
    st.write(f"**Search Results for:** *{query}*")

    with st.spinner("Searching database..."):
        try:
            results = retrieve_models(
                query=query,
                chroma_dir=CHROMA_DIR,
                db_path=DB_PATH,
                top_k_chunks=60,
                top_n_models=top_n,
                filters=where_filter # type: ignore
            )

            if not results:
                st.warning("No matching hardware models found for this query/filter combination.")
            else:
                for res in results:
                    vendor_badge = "🔵 Ericsson" if res["vendor"] == "Ericsson" else "🟢 Nokia"
                    airtel_badge = "✅ Airtel Bought" if res["airtel_bought"] else "❌ Not Bought"

                    header_title = f"{vendor_badge} | {res['model']}"
                    if res.get("full_name"):
                        header_title += f" — *{res['full_name']}*"

                    score_display = (
                        f"`{res['top_score']:.4f}`"
                        if res.get("top_score") is not None
                        else "`N/A`"
                    )

                    # ── Layout: model info LEFT, page expander RIGHT ───────────
                    col_info, col_pages = st.columns([3, 2], gap="large")

                    with col_info:
                        st.subheader(header_title)
                        meta_cols = st.columns(3)
                        meta_cols[0].markdown(f"**Score:** {score_display}")
                        meta_cols[1].markdown(f"**Status:** {airtel_badge}")
                        meta_cols[2].markdown(f"**Source:** `{res['source_file']}`")

                    with col_pages:
                        # ── Excel-only fallback card ──────────────────────────
                        if not res.get("matched_chunks") and res.get("excel_rows"):
                            st.markdown(
                                '<span class="excel-only-badge">📊 Excel DB — No PDF</span>',
                                unsafe_allow_html=True
                            )
                            with st.expander("📋 View Spec Sheet"):
                                # Add scrollable container
                                with st.container(height=300, border=False):
                                    for row in res["excel_rows"]:
                                        clean_row = {
                                            k: v for k, v in row.items()
                                            if v not in (None, "", "None") and k != "row_id"
                                        }
                                        for field, value in clean_row.items():
                                            st.markdown(
                                                f"**{field.replace('_', ' ').title()}:** `{value}`"
                                            )

                        else:
                            pdf_path = resolve_pdf_path(res["source_file"])

                            if not pdf_path:
                                st.error(f"Could not locate source PDF for {res['source_file']}")
                            else:
                                display_pages = res.get("relevant_pages") or build_display_pages(res, pdf_path)
                                matched_pages_set = {c["page"] for c in res["matched_chunks"]}
                                matched_text_by_page = {c["page"]: c for c in res["matched_chunks"]}

                                n_matched = len(matched_pages_set)
                                n_total = len(display_pages)
                                expander_label = f"📄 Pages {res['page_range']} ({n_matched} matched / {n_total} total)"

                                with st.expander(expander_label):
                                    # Added scrollable container for the PDF Pages as requested previously!
                                    with st.container(height=650, border=False):
                                        for page_num in display_pages:
                                            is_match = page_num in matched_pages_set

                                            if is_match:
                                                score = matched_text_by_page[page_num]["score"]
                                                # Included the newly styled similarity badge inside the markdown
                                                st.markdown(f"### Page {page_num} <span class='similarity-badge'>match score: {score:.4f}</span>", unsafe_allow_html=True)
                                            else:
                                                st.markdown(f"### Page {page_num}")

                                            page_img = render_pdf_page_as_image(pdf_path, page_num, dpi=150)
                                            if page_img:
                                                st.image(page_img, use_container_width=True)
                                            else:
                                                st.warning(f"Could not render page {page_num}")

                                            if is_match:
                                                st.info(matched_text_by_page[page_num]["text"])

                                            st.markdown("---")

                    st.markdown("<hr>", unsafe_allow_html=True)

        except Exception as e:
            st.error(f"Error executing search: {e}")

            