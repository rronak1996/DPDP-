"""Evidence domain models."""
import uuid
from typing import Optional
from pydantic import BaseModel, Field
from app.models.evidence import EvidenceType


class EvidenceItem(BaseModel):
    id: str = Field(default_factory=lambda: f"ev_{uuid.uuid4().hex[:8]}")
    control_id: Optional[str] = None
    category: str  # notice_transparency, consent, purpose_limitation, retention, etc.
    type: EvidenceType = EvidenceType.PAGE_TEXT
    evidence_type: str = "AUTOMATED_OBSERVATION"  # AUTOMATED_OBSERVATION, WEBSITE_DECLARATION, etc.
    source: str = ""
    source_url: Optional[str] = None
    page_url: Optional[str] = None
    source_type: str = "PRIMARY_DOMAIN"  # PRIMARY_DOMAIN, FIRST_PARTY_SUBDOMAIN, EXTERNAL_PRIVACY_PROVIDER, ORGANISATION_DECLARATION
    original_text: str = ""
    normalized_text: str = ""
    dom_selector: Optional[str] = None
    extraction_method: str = "DOM_TEXT"
    confidence: float = 1.0
