"""Base interface and data models for compliance evaluation engines."""
from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.finding import FindingStatus
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile


class CheckResult(BaseModel):
    check_id: str
    control_id: str = ""
    title: str
    status: FindingStatus
    severity: str = "HIGH"  # CRITICAL, HIGH, MEDIUM, LOW, INFORMATIONAL
    confidence: float = 1.0
    evidence_type: str = "AUTOMATED_OBSERVATION"
    description: str = ""
    impact: str = ""
    recommendation: str = ""
    verification_method: str = "AUTOMATED_ANALYSIS"
    requires_human_review: bool = False
    deduction: int = 0
    points_awarded: int = 100
    evidence_ids: List[str] = Field(default_factory=list)


class EngineEvaluationResult(BaseModel):
    category: str
    status: FindingStatus
    score: int = 100
    checks: List[CheckResult] = Field(default_factory=list)


class ComplianceEngine(ABC):
    """Abstract base class for DPDP compliance rule engines."""
    category: str

    @abstractmethod
    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        """Evaluates extracted evidence, form fields, and organisation profile against statutory DPDP controls."""
        pass
