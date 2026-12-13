"""Retention Engine evaluating data retention disclosures and backend erasure under DPDP Section 8(7)."""
import re
from typing import List, Optional
from app.models.finding import FindingStatus, ComplianceCategory
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile

EXPLICIT_PERIOD_RE = re.compile(
    r"\b(\d+\s*(?:months?|years?|days?|weeks?)|until account deletion|while your account remains active|following account closure|upon termination|after you close your account)\b",
    re.I,
)
VAGUE_RETENTION_RE = re.compile(
    r"\b(as long as necessary|as needed|at our (?:sole )?discretion|indefinitely|for an indefinite period|for as long as)\b",
    re.I,
)
RETENTION_MENTION_RE = re.compile(
    r"\b(retain|retention|stored|storage duration|data deletion|keep your (?:data|information)|data (?:is|are) (?:kept|stored)|how long (?:we|your)|deletion policy|erasure|erase)\b",
    re.I,
)
PRIVACY_POLICY_RE = re.compile(
    r"\b(privacy policy|privacy notice|data protection|personal data|cookie policy|data policy)\b", re.I
)


class RetentionEngine(ComplianceEngine):
    category = ComplianceCategory.RETENTION

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        retention_ev = [e for e in evidence if e.category in ("retention", "erasure") or e.control_id.startswith("DPDP-RETN")]
        retention_ev_ids = [e.id for e in retention_ev]
        visible_text = snapshot.get_all_visible_text()

        privacy_links = [lk for lk in snapshot.links if lk.is_privacy_related]
        has_privacy_link = len(privacy_links) > 0
        has_privacy_text = bool(PRIVACY_POLICY_RE.search(visible_text))

        has_retention_mention = bool(RETENTION_MENTION_RE.search(visible_text)) or len(retention_ev) > 0
        has_explicit_period = bool(EXPLICIT_PERIOD_RE.search(visible_text))
        for ptext in snapshot.linked_privacy_texts:
            if RETENTION_MENTION_RE.search(ptext):
                has_retention_mention = True
            if EXPLICIT_PERIOD_RE.search(ptext):
                has_explicit_period = True

        # Check 1: retention_statement_exists (DPDP-RETN-001)
        if has_retention_mention or has_explicit_period:
            checks.append(CheckResult(
                check_id="retention_statement_exists",
                control_id="DPDP-RETN-001",
                title="Retention Statement Detected",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.90,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                deduction=0,
                description="Information regarding data storage and retention policy was identified in the visible content.",
                recommendation="Maintain easily accessible data retention disclosures.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=retention_ev_ids,
            ))
        elif has_privacy_link or has_privacy_text:
            checks.append(CheckResult(
                check_id="retention_statement_exists",
                control_id="DPDP-RETN-001",
                title="Retention Policy Likely in Linked Document",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.80,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=70,
                deduction=15,
                requires_human_review=True,
                description=f"A privacy document or policy link was detected ({len(privacy_links)} privacy link(s)), but no explicit retention statement was found in the scanned page text. Retention terms may exist only in the linked policy.",
                recommendation="Include a summary retention statement on the data collection page, not only inside a linked document.",
                verification_method="PAGE_CONTENT_ANALYSIS",
                evidence_ids=retention_ev_ids,
            ))
            score -= 15
        else:
            checks.append(CheckResult(
                check_id="retention_statement_exists",
                control_id="DPDP-RETN-001",
                title="No Retention Information Detected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.85,
                evidence_type="MISSING",
                points_awarded=30,
                deduction=30,
                description="No information regarding how long personal data will be stored, and no privacy policy link, was detected in the scanned content.",
                recommendation="Provide information regarding how long personal data will be stored or criteria used to determine duration.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 30

        # Check 2: explicit_period_specified (DPDP-RETN-001)
        if has_explicit_period:
            period_match = EXPLICIT_PERIOD_RE.search(visible_text)
            matched_phrase = period_match.group(0) if period_match else "defined timeline"
            checks.append(CheckResult(
                check_id="explicit_period_specified",
                control_id="DPDP-RETN-001",
                title="Explicit Retention Duration Identified",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.90,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                deduction=0,
                description=f"A concrete retention timeline or trigger was identified: '{matched_phrase}'.",
                recommendation="Enforce automated deletion or anonymization upon reaching this timeline.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=retention_ev_ids,
            ))
        elif has_retention_mention:
            checks.append(CheckResult(
                check_id="explicit_period_specified",
                control_id="DPDP-RETN-001",
                title="Retention Timeline Not Explicitly Defined",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.80,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=60,
                deduction=30,
                description="General retention statements were detected, but no explicit time duration or objective deletion criteria was specified.",
                recommendation="Define a concrete retention timeline or objective criteria for data deletion/anonymization.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=retention_ev_ids,
            ))
            score -= 30
        elif has_privacy_link or has_privacy_text:
            checks.append(CheckResult(
                check_id="explicit_period_specified",
                control_id="DPDP-RETN-001",
                title="Retention Duration: Referenced in External Policy Only",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.75,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=65,
                deduction=25,
                description="Retention period information could not be extracted from the scanned page. It may be covered in a linked privacy policy.",
                recommendation="Add a visible, page-level retention period or trigger criteria for transparency.",
                verification_method="PAGE_CONTENT_ANALYSIS",
                evidence_ids=retention_ev_ids,
            ))
            score -= 25
        else:
            checks.append(CheckResult(
                check_id="explicit_period_specified",
                control_id="DPDP-RETN-001",
                title="Retention Period Unable to Determine",
                status=FindingStatus.UNABLE_TO_DETERMINE,
                severity="HIGH",
                confidence=0.70,
                evidence_type="MISSING",
                points_awarded=40,
                deduction=40,
                description="Unable to determine retention duration as no policy statements, privacy links, or retention keywords were detected.",
                recommendation="Add a clear retention schedule to privacy disclosures.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 40

        # Check 3: non_vague_retention (DPDP-RETN-001)
        has_vague_retention = bool(VAGUE_RETENTION_RE.search(visible_text))
        if has_vague_retention:
            vague_match = VAGUE_RETENTION_RE.search(visible_text)
            matched_phrase = vague_match.group(0) if vague_match else "as long as necessary"
            checks.append(CheckResult(
                check_id="non_vague_retention",
                control_id="DPDP-RETN-001",
                title="Vague or Indeterminate Retention Wording Detected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="MEDIUM",
                confidence=0.85,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=60,
                deduction=20,
                description=f"Indeterminate phrase '{matched_phrase}' detected without specific objective constraints.",
                impact="Vague retention promises do not satisfy statutory erasure obligations under Section 8(7).",
                recommendation="Clarify ambiguous retention phrases by specifying business or statutory retention triggers.",
                verification_method="TEXT_ANALYSIS",
                evidence_ids=retention_ev_ids,
            ))
            score -= 20
        else:
            checks.append(CheckResult(
                check_id="non_vague_retention",
                control_id="DPDP-RETN-001",
                title="Retention Specificity",
                status=FindingStatus.PASS,
                severity="MEDIUM",
                confidence=0.88,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                deduction=0,
                description="No indeterminate catch-all retention phrases were detected.",
                recommendation="Maintain specific retention policies.",
                verification_method="TEXT_ANALYSIS",
                evidence_ids=retention_ev_ids,
            ))

        final_score = max(0, min(100, score))
        final_status = (
            FindingStatus.PASS if final_score >= 80 and has_explicit_period
            else FindingStatus.POTENTIAL_GAP if any(c.status == FindingStatus.POTENTIAL_GAP for c in checks)
            else FindingStatus.UNABLE_TO_DETERMINE
        )

        return EngineEvaluationResult(
            category=ComplianceCategory.RETENTION,
            status=final_status,
            score=final_score,
            checks=checks,
        )
