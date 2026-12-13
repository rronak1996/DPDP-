"""Notice & Transparency Analyzer evaluating DPDP Section 5 requirements."""
import re
from typing import List, Optional
from app.models.finding import FindingStatus
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile

PRIVACY_DOC_RE = re.compile(r"\b(privacy policy|privacy notice|data protection notice|data policy)\b", re.I)
LANGUAGE_RE = re.compile(r"\b(hindi|bengali|tamil|telugu|marathi|gujarati|kannada|malayalam|odia|punjabi|assamese|urdu|sanskrit|language selector|select language|choose language)\b", re.I)


class NoticeAnalyzer(ComplianceEngine):
    category = "Notice & Transparency"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        notice_ev = [e for e in evidence if e.control_id == "DPDP-NOTC-001" or e.category in ("notice_transparency", "consent")]
        notice_ev_ids = [e.id for e in notice_ev]

        privacy_links = [lk for lk in snapshot.links if lk.is_privacy_related]
        has_privacy_link = len(privacy_links) > 0
        has_linked_text = len(snapshot.linked_privacy_texts) > 0
        all_visible = snapshot.get_all_visible_text().lower()

        # Check 1: DPDP-NOTC-001 Privacy Notice Accessibility & Itemisation
        if has_privacy_link and has_linked_text:
            checks.append(CheckResult(
                check_id="notice_accessible_itemised",
                control_id="DPDP-NOTC-001",
                title="Privacy Notice Disclosed and Retrievable",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.96,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description=f"A distinct privacy policy document was discovered ({len(privacy_links)} link(s)) and its content was retrieved.",
                recommendation="Ensure the notice clearly itemises personal data categories and processing purposes.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=notice_ev_ids,
            ))
        elif has_privacy_link:
            checks.append(CheckResult(
                check_id="notice_accessible_itemised",
                control_id="DPDP-NOTC-001",
                title="Privacy Notice Link Present (External/Unfetched Content)",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.88,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=80,
                description=f"Privacy policy link(s) detected: {', '.join([l.text or l.href for l in privacy_links[:2]])}.",
                recommendation="Maintain easily identifiable and accessible notice links across all user workflows.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=notice_ev_ids,
            ))
        elif bool(PRIVACY_DOC_RE.search(all_visible)):
            checks.append(CheckResult(
                check_id="notice_accessible_itemised",
                control_id="DPDP-NOTC-001",
                title="Privacy Notice Language in Page Text Only",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.82,
                evidence_type="WEBSITE_DECLARATION",
                deduction=25,
                points_awarded=75,
                description="Privacy disclosures were mentioned in page text, but no dedicated privacy notice link was identified.",
                recommendation="Provide a persistent, standardized link to an itemised privacy notice.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=notice_ev_ids,
            ))
            score -= 25
        else:
            checks.append(CheckResult(
                check_id="notice_accessible_itemised",
                control_id="DPDP-NOTC-001",
                title="No Privacy Notice Detected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="CRITICAL",
                confidence=0.90,
                evidence_type="MISSING",
                deduction=50,
                points_awarded=50,
                description="No privacy policy link, notice header, or disclosure text was identified on the scanned page.",
                recommendation="Under Section 5(1), a clear itemised notice must accompany or precede data collection.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 50

        # Check 2: DPDP-NOTC-002 Multilingual Notice Option (Section 5(3))
        has_multilingual = bool(LANGUAGE_RE.search(all_visible))
        if has_multilingual:
            checks.append(CheckResult(
                check_id="notice_multilingual_support",
                control_id="DPDP-NOTC-002",
                title="Multilingual Notice Language Option Detected",
                status=FindingStatus.PASS,
                severity="MEDIUM",
                confidence=0.85,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description="Evidence of language selection or Indian scheduled languages was detected in page elements.",
                recommendation="Ensure the full privacy notice is accurately translated across offered languages.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=notice_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="notice_multilingual_support",
                control_id="DPDP-NOTC-002",
                title="Multilingual Option: Organisation Review Required",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="MEDIUM",
                confidence=0.75,
                evidence_type="ORGANISATION_DECLARATION",
                requires_human_review=True,
                points_awarded=80,
                description="No automated language selector or Eighth Schedule language toggle was observed on the page.",
                recommendation="Review Section 5(3) requirement to offer notice in English or any 8th Schedule language.",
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
