"""Evidence extraction and normalization package."""
from app.evidence.models import EvidenceItem
from app.evidence.normalizer import normalize_text
from app.evidence.extractor import extract_evidence

__all__ = ["EvidenceItem", "normalize_text", "extract_evidence"]
