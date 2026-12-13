"""Data Principal Rights Analyzer evaluating DPDP Sections 11, 12, and 14."""
import re
from typing import List, Optional
from app.models.finding import FindingStatus
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile

RIGHTS_SUMMARY_RE = re.compile(r"\b(right to (?:access|know|information|summary)|summary of personal data|identities of.*(?:third part|data fiduciary))\b", re.I)
RIGHTS_CORRECTION_ERASURE_RE = re.compile(r"\b(right to (?:correction|rectification|update|erasure|deletion)|request deletion|correct your (?:data|information)|erase your personal data)\b", re.I)
NOMINATION_RE = re.compile(r"\b(nomination|nominate (?:any other individual|a person)|in the event of death|incapacity)\b", re.I)


class DataPrincipalRightsAnalyzer(ComplianceEngine):
    category = "Data Principal Rights"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        rights_ev = [e for e in evidence if e.control_id == "DPDP-RGHT-001" or e.category == "rights"]
        rights_ev_ids = [e.id for e in rights_ev]
        visible_text = snapshot.get_all_visible_text()

        has_summary_rights = bool(RIGHTS_SUMMARY_RE.search(visible_text))
        has_erasure_rights = bool(RIGHTS_CORRECTION_ERASURE_RE.search(visible_text))
        has_nomination = bool(NOMINATION_RE.search(visible_text))

        # Check 1: DPDP-RGHT-001 Right to Information, Correction & Erasure (Sections 11 & 12)
        if has_summary_rights or has_erasure_rights or rights_ev:
            checks.append(CheckResult(
                check_id="principal_rights_disclosed",
                control_id="DPDP-RGHT-001",
                title="Data Principal Rights Disclosed",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.92,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description="Statutory rights to access personal data summaries, request correction, and demand erasure are disclosed in public policies.",
                recommendation="Ensure operational fulfillment processes comply with prescribed statutory response timelines.",
                verification_method="WEBSITE_DECLARATION",
                evidence_ids=rights_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="principal_rights_disclosed",
                control_id="DPDP-RGHT-001",
                title="Data Principal Rights Undetected in Disclosures",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.85,
                evidence_type="MISSING",
                deduction=35,
                points_awarded=65,
                description="No explicit statements enumerating Data Principal rights to information, correction, or erasure were identified in public content.",
                recommendation="Under Sections 11 & 12, prominently publish rights for data principals to access, correct, and request erasure of personal data.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 35

        # Check 2: DPDP-RGHT-002 Right of Nomination (Section 14)
        if has_nomination:
            checks.append(CheckResult(
                check_id="nomination_right_supported",
                control_id="DPDP-RGHT-002",
                title="Nomination Right Disclosed",
                status=FindingStatus.PASS,
                severity="MEDIUM",
                confidence=0.90,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description="Provisions for data principal nomination in the event of death or incapacity are explicitly stated in privacy documentation.",
                recommendation="Maintain accessible digital mechanisms for principals to register nominee details.",
                verification_method="WEBSITE_DECLARATION",
                evidence_ids=rights_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="nomination_right_supported",
                control_id="DPDP-RGHT-002",
                title="Nomination Process: Organisation Review Required",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="MEDIUM",
                confidence=0.75,
                evidence_type="ORGANISATION_DECLARATION",
                requires_human_review=True,
                points_awarded=80,
                description="No nomination facility was observed on public pages. Section 14 mandates a right of nomination for all data principals.",
                recommendation="Provide an authenticated workflow in account settings for users to designate a nominee under Section 14.",
                verification_method="HUMAN_REVIEW_REQUIRED",
                evidence_ids=[],
            ))

        primary_status = FindingStatus.PASS if score >= 80 else FindingStatus.POTENTIAL_GAP

        return EngineEvaluationResult(
            category=self.category,
            status=primary_status,
            score=max(0, score),
            checks=checks,
        )
