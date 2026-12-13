"""Data Minimisation Analyzer evaluating DPDP Section 6(1) necessity & proportionality."""
from typing import List, Optional
from app.models.finding import FindingStatus
from app.models.field import PiiCategory
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile

HIGH_IMPACT_CATEGORIES = {
    PiiCategory.GOVERNMENT_ID: "Government Identifier (Aadhaar/PAN/Passport)",
    PiiCategory.FINANCIAL: "Financial Information (Bank/Card/Payment)",
    PiiCategory.HEALTH: "Health or Medical Data",
}


class DataMinimisationAnalyzer(ComplianceEngine):
    category = "Data Minimisation"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        minimisation_ev = [e for e in evidence if e.control_id == "DPDP-MINM-001" or e.category in ("data_minimisation", "general")]
        minimisation_ev_ids = [e.id for e in minimisation_ev]

        high_impact_fields = [f for f in fields if f.pii_category in HIGH_IMPACT_CATEGORIES]
        standard_fields = [f for f in fields if f.pii_category not in HIGH_IMPACT_CATEGORIES and f.pii_category != PiiCategory.UNKNOWN]

        # Check 1: DPDP-MINM-001 Necessity & Proportionality of Collected Data
        if high_impact_fields:
            detected_types = list({HIGH_IMPACT_CATEGORIES[f.pii_category] for f in high_impact_fields})
            field_names = [f.name or f.label or "unnamed_field" for f in high_impact_fields]

            checks.append(CheckResult(
                check_id="data_minimisation_review",
                control_id="DPDP-MINM-001",
                title="Potentially High-Impact Personal Data Detected",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="HIGH",
                confidence=0.88,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=70,
                requires_human_review=True,
                description=(
                    f"Input fields associated with {', '.join(detected_types)} were detected: "
                    f"({', '.join(field_names)}). Under Section 6(1), collection must be strictly limited to data necessary for the specified purpose."
                ),
                impact="Collecting high-impact data increases regulatory scrutiny and exposure to fiduciary penalties under Section 33.",
                recommendation="Review whether gathering high-impact identifiers is strictly indispensable for service provision or legally mandated.",
                verification_method="FORM_ANALYSIS",
                evidence_ids=minimisation_ev_ids,
            ))
            score -= 30
        elif fields:
            checks.append(CheckResult(
                check_id="data_minimisation_review",
                control_id="DPDP-MINM-001",
                title="Standard Personal Data Fields Proportional",
                status=FindingStatus.PASS,
                severity="LOW",
                confidence=0.92,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=100,
                description=f"{len(fields)} form field(s) detected. All appear proportional to standard online workflows without unnecessary high-impact data requests.",
                recommendation="Continue applying data minimisation principles to any future form modifications.",
                verification_method="FORM_ANALYSIS",
                evidence_ids=minimisation_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="data_minimisation_review",
                control_id="DPDP-MINM-001",
                title="No Personal Data Input Fields Observed",
                status=FindingStatus.PASS,
                severity="LOW",
                confidence=0.95,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=100,
                description="No interactive data collection form fields were identified on the scanned page.",
                recommendation="Maintain strict minimisation whenever user input forms are deployed.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))

        primary_status = FindingStatus.PASS if score >= 80 else (FindingStatus.REVIEW_REQUIRED if high_impact_fields else FindingStatus.POTENTIAL_GAP)

        return EngineEvaluationResult(
            category=self.category,
            status=primary_status,
            score=max(0, score),
            checks=checks,
        )
