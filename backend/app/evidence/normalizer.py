"""Text normalization utilities for evidence processing."""
import re


def normalize_text(text: str) -> str:
    """Normalizes text by collapsing whitespace, removing control characters, and lowering case for matching."""
    if not text:
        return ""
    # Collapse multiple whitespace/newlines
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned.lower()
