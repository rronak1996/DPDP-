"""Finding schema for API response with full auditability."""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict
from app.models.finding import FindingStatus, ComplianceCategory


class FindingResponse(BaseModel):
    id: str
    control_id: Optional[str] = ""
    category: str
    status: str
    title: str
    description: str
    recommendation: str
    impact: Optional[str] = ""
    severity: Optional[str] = "MEDIUM"
    confidence: float = 1.0
    evidence_type: Optional[str] = "AUTOMATED_OBSERVATION"
    verification_method: Optional[str] = "AUTOMATED_ANALYSIS"
    requires_human_review: bool = False
    evidence_ids: List[str] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
