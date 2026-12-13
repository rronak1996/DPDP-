"""Grievance Redressal Analyzer evaluating DPDP Section 8(9) & Section 13 requirements."""
import re
from typing import List, Optional
from app.models.finding import FindingStatus
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile

GRIEVANCE_OFFICER_RE = re.compile(
    r"\b(grievance officer|data protection officer|\bdpo\b|privacy officer|nodal officer)\b",
    re.I,
)
GRIEVANCE_CONTACT_RE = re.compile(
    r"\b(grievance(?:s)?|redressal|complaint(?:s)?|privacy contact|contact our privacy|dpo@|privacy@|nodal@|legal@)\b",
    re.I,
)
EMAIL_PATTERN_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")


class GrievanceAnalyzer(ComplianceEngine):
    category = "Grievance Redressal"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        grievance_ev = [e for e in evidence if e.control_id == "DPDP-GRIEV-001" or e.category == "grievance"]
        grievance_ev_ids = [e.id for e in grievance_ev]
        visible_text = snapshot.get_all_visible_text()

        has_officer = bool(GRIEVANCE_OFFICER_RE.search(visible_text))
        has_contact = bool(GRIEVANCE_CONTACT_RE.search(visible_text)) or bool(grievance_ev)
        emails = EMAIL_PATTERN_RE.findall(visible_text)
        relevant_emails = [em for em in emails if any(kw in em.lower() for kw in ("privacy", "dpo", "grievance", "legal", "nodal", "compliance"))]

        # Check 1: DPDP-GRIEV-001 Grievance Redressal Mechanism & Officer Contact (Section 8(9) & 13)
        if has_officer and (relevant_emails or has_contact):
            contact_snippet = f"Officer identified with contact channel: {relevant_emails[0]}" if relevant_emails else "Designated officer details published in documentation."
            checks.append(CheckResult(
                check_id="grievance_mechanism_disclosed",
                control_id="DPDP-GRIEV-001",
                title="Grievance Redressal Officer & Contact Disclosed",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.96,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description=f"Public evidence of an identifiable Grievance Officer and dedicated escalation channel was observed. {contact_snippet}",
                recommendation="Ensure operational turnaround times for grievance resolution adhere to statutory limits (prior to escalation to the Board).",
                verification_method="WEBSITE_DECLARATION",
                evidence_ids=grievance_ev_ids,
            ))
        elif has_contact or relevant_emails or grievance_ev:
            checks.append(CheckResult(
                check_id="grievance_mechanism_disclosed",
                control_id="DPDP-GRIEV-001",
                title="General Privacy Contact Identified (Officer Title Unspecified)",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.86,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=85,
                description="A privacy contact channel was detected, but the formal designation 'Grievance Officer' or specific officer name was not explicitly observed.",
                recommendation="Prominently specify the exact name, designation, and physical/email address of the designated Grievance Officer as required under Section 8(9).",
                verification_method="WEBSITE_DECLARATION",
                evidence_ids=grievance_ev_ids,
            ))
        elif profile and profile.has_grievance_mechanism:
            checks.append(CheckResult(
                check_id="grievance_mechanism_disclosed",
                control_id="DPDP-GRIEV-001",
                title="Grievance Mechanism: Organisation Declared",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="HIGH",
                confidence=0.80,
                evidence_type="ORGANISATION_DECLARATION",
                requires_human_review=True,
                points_awarded=75,
                description="Organisation profile declares an existing grievance mechanism, but public web disclosures were not identified by the scanner.",
                recommendation="Publish the Grievance Officer's contact details on public website footers and privacy disclosures.",
                verification_method="ORGANISATION_DECLARATION",
                evidence_ids=[],
            ))
            score -= 25
        else:
            checks.append(CheckResult(
                check_id="grievance_mechanism_disclosed",
                control_id="DPDP-GRIEV-001",
                title="No Grievance Redressal Contact Detected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="CRITICAL",
                confidence=0.90,
                evidence_type="MISSING",
                deduction=40,
                points_awarded=60,
                description="No Grievance Officer contact details, redressal procedure, or dedicated privacy liaison was found in scanned content.",
                recommendation="Publish the contact details of a designated Grievance Officer to satisfy mandatory requirements under Sections 8(9) & 13.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 40

        primary_status = FindingStatus.PASS if score >= 80 else FindingStatus.POTENTIAL_GAP

        return EngineEvaluationResult(
            category=self.category,
            status=primary_status,
            score=max(0, score),
            checks=checks,
        )
