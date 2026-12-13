"""Purpose Limitation Engine evaluating data minimization and purpose clarity under DPDP Section 6(1)."""
import re
from typing import List, Optional
from app.models.finding import FindingStatus, ComplianceCategory
from app.models.field import PiiCategory
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile

PURPOSE_PATTERNS = re.compile(
    r"\b(purpose\s*(?:of collection|is)?|we collect\s*(?:your)?|information is used (?:for|to)|in order to\s+\w+|for account creation|for newsletter|for service delivery|collect(?:ing|s)? (?:your |personal )?(?:data|information)|data (?:we|is) (?:use|collect|process))\b",
    re.I,
)
VAGUE_PURPOSE_PATTERNS = re.compile(
    r"\b(general business purposes|improve our services and other|any lawful purpose|all related purposes|at our discretion|various purposes)\b",
    re.I,
)
PRIVACY_POLICY_RE = re.compile(
    r"\b(privacy policy|privacy notice|data protection notice|our privacy|personal data policy)\b", re.I
)


class PurposeEngine(ComplianceEngine):
    category = ComplianceCategory.PURPOSE_LIMITATION

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        purpose_ev = [e for e in evidence if e.category in ("purpose_limitation", "purpose") or e.control_id == "DPDP-PURP-001"]
        purpose_ev_ids = [e.id for e in purpose_ev]
        all_visible_text = snapshot.get_all_visible_text()

        privacy_links = [lk for lk in snapshot.links if lk.is_privacy_related]
        has_privacy_link = len(privacy_links) > 0
        has_privacy_text = bool(PRIVACY_POLICY_RE.search(all_visible_text))

        # Check 1: declared_purpose_present (DPDP-PURP-001)
        has_purpose = (
            bool(PURPOSE_PATTERNS.search(all_visible_text))
            or len(purpose_ev) > 0
        )
        for ptext in snapshot.linked_privacy_texts:
            if PURPOSE_PATTERNS.search(ptext):
                has_purpose = True
                break

        if has_purpose:
            checks.append(CheckResult(
                check_id="declared_purpose_present",
                control_id="DPDP-PURP-001",
                title="Declared Processing Purpose Identified",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.90,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                deduction=0,
                description="A stated purpose for personal data processing was detected on the form or page.",
                recommendation="Maintain specific and clear purpose disclosures.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=purpose_ev_ids,
            ))
        elif has_privacy_link or has_privacy_text:
            checks.append(CheckResult(
                check_id="declared_purpose_present",
                control_id="DPDP-PURP-001",
                title="Purpose Referenced via Privacy Document",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.80,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=75,
                deduction=20,
                requires_human_review=True,
                description=f"A privacy document link or notice was detected, but no explicit purpose statement was found in the scanned page text. Purpose may be buried in a linked policy ({len(privacy_links)} privacy link(s) found).",
                recommendation="State the specific purpose of data collection directly on the page or form, not only in a linked document.",
                verification_method="PAGE_CONTENT_ANALYSIS",
                evidence_ids=purpose_ev_ids,
            ))
            score -= 20
        else:
            checks.append(CheckResult(
                check_id="declared_purpose_present",
                control_id="DPDP-PURP-001",
                title="Declared Purpose Missing or Undetected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.85,
                evidence_type="MISSING",
                points_awarded=35,
                deduction=40,
                description="No specific processing purpose or privacy document link could be identified in the scanned page content.",
                recommendation="Clearly declare the specific purpose for data collection at or before the point of collection.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 40

        # Check 2: field_necessity_alignment (DPDP-MINM-001)
        disproportionate_fields = [
            f for f in fields
            if f.pii_category in (PiiCategory.GOVERNMENT_ID, PiiCategory.FINANCIAL, PiiCategory.HEALTH)
        ]

        if not disproportionate_fields:
            has_any_fields = len(fields) > 0
            if has_any_fields:
                field_summary = f"{len(fields)} form field(s) detected — all appear proportionate to standard online workflows."
            else:
                field_summary = "No data collection form fields were detected on the scanned page."

            checks.append(CheckResult(
                check_id="field_necessity_alignment",
                control_id="DPDP-MINM-001",
                title="Field Necessity & Proportionality",
                status=FindingStatus.PASS,
                severity="MEDIUM",
                confidence=0.90,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=100,
                deduction=0,
                description=f"Fields collected appear proportionate to the declared processing context. {field_summary}",
                recommendation="Continue collecting only fields necessary for the specific service.",
                verification_method="FORM_ANALYSIS",
                evidence_ids=purpose_ev_ids,
            ))
        else:
            disprop_names = [f.label or f.name or "field" for f in disproportionate_fields]
            checks.append(CheckResult(
                check_id="field_necessity_alignment",
                control_id="DPDP-MINM-001",
                title="Disproportionate Personal Data Fields Detected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.90,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=40,
                deduction=40,
                description=(
                    f"Fields requesting sensitive personal data ({', '.join(disprop_names)}) were detected. "
                    "Collecting sensitive personal data for standard web forms may exceed necessity principles."
                ),
                recommendation="Assess whether sensitive data collection is legally required or directly essential for the declared service.",
                verification_method="FORM_ANALYSIS",
                evidence_ids=purpose_ev_ids,
            ))
            score -= 40

        # Check 3: vague_purpose_wording (DPDP-PURP-001)
        has_vague_purpose = bool(VAGUE_PURPOSE_PATTERNS.search(all_visible_text))
        if has_vague_purpose:
            vague_match = VAGUE_PURPOSE_PATTERNS.search(all_visible_text)
            matched_phrase = vague_match.group(0) if vague_match else "catch-all purpose"
            checks.append(CheckResult(
                check_id="vague_purpose_wording",
                control_id="DPDP-PURP-001",
                title="Vague or Indeterminate Purpose Phrasing Detected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="MEDIUM",
                confidence=0.85,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=60,
                deduction=20,
                description=f"Phrasing '{matched_phrase}' detected in page content, which may not satisfy specific purpose clarity requirements.",
                recommendation="Replace indeterminate purpose phrases with specific, defined operational purposes.",
                verification_method="TEXT_ANALYSIS",
                evidence_ids=purpose_ev_ids,
            ))
            score -= 20

        final_score = max(0, min(100, score))
        final_status = (
            FindingStatus.PASS if final_score >= 80
            else FindingStatus.POTENTIAL_GAP if any(c.status == FindingStatus.POTENTIAL_GAP for c in checks)
            else FindingStatus.REVIEW_REQUIRED
        )

        return EngineEvaluationResult(
            category=ComplianceCategory.PURPOSE_LIMITATION,
            status=final_status,
            score=final_score,
            checks=checks,
        )
