"""Evidence schema for API response."""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict
from app.models.evidence import EvidenceType


class EvidenceResponse(BaseModel):
    id: str
    control_id: Optional[str] = ""
    category: str
    type: Optional[str] = "TEXT_SNIPPET"
    evidence_type: Optional[str] = "WEBSITE_DECLARATION"
    source: str
    source_url: Optional[str] = ""
    page_url: Optional[str] = ""
    source_type: Optional[str] = "HTML_VISIBLE_TEXT"
    dom_selector: Optional[str] = None
    extraction_method: Optional[str] = "REGEX_RULE"
    text: str
    confidence: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
