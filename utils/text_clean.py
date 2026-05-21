import re
import unicodedata


def clean_text(text: str) -> str:
    """
    Cleans garbled Unicode artifacts from PDF extraction.
    Handles encoding issues common in Ericsson/Nokia PDFs.
    """
    if not text:
        return ""

    # Remove non-printable / control characters (keep newlines, tabs)
    text = "".join(
        ch for ch in text
        if unicodedata.category(ch)[0] != "C" or ch in ("\n", "\t", "\r")
    )

    # Remove sequences of garbled Unicode (3+ consecutive non-ASCII chars)
    text = re.sub(r"[^\x00-\x7F]{3,}", " ", text)

    # Collapse multiple spaces
    text = re.sub(r" {2,}", " ", text)

    # Collapse 3+ newlines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def extract_section_title(text: str) -> str:
    """
    Extracts the first non-empty line as a section heading fallback.
    """
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    return lines[0] if lines else "Unknown Section"
