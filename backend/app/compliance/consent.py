"""Consent Engine evaluating DPDP Section 6 consent requirements."""
import re
from typing import List, Optional
from app.models.finding import FindingStatus, ComplianceCategory
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot
from app.compliance.applicability import OrganisationProfile

WITHDRAWAL_RE = re.compile(r"\b(withdraw|opt[- ]out|unsubscribe|revoke|cancel consent|withdraw consent|right to withdraw)\b", re.I)
PURPOSE_RE = re.compile(r"\b(purpose|in order to|for the purpose of|used to|service delivery|account creation)\b", re.I)
CONSENT_KEYWORD_RE = re.compile(r"\b(consent|agree|accept|authorize|i agree|i consent|opt-in|data principal)\b", re.I)
PRIVACY_POLICY_RE = re.compile(r"\b(privacy policy|privacy notice|data protection|personal data|cookie policy)\b", re.I)


class ConsentEngine(ComplianceEngine):
    category = ComplianceCategory.CONSENT

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        # Find consent evidence IDs
        consent_evidence = [e for e in evidence if e.category in ("consent", "notice_transparency") or e.control_id.startswith("DPDP-CONS")]
        consent_ev_ids = [e.id for e in consent_evidence]
        all_visible_text = snapshot.get_all_visible_text()

        privacy_links = [lk for lk in snapshot.links if lk.is_privacy_related]
        has_privacy_link = len(privacy_links) > 0
        has_consent_text = bool(CONSENT_KEYWORD_RE.search(all_visible_text))
        has_privacy_text = bool(PRIVACY_POLICY_RE.search(all_visible_text))

        # Check 1: consent_mechanism_detected (DPDP-CONS-001)
        has_controls = len(snapshot.consent_controls) > 0
        pre_ticked = any(c.is_checked for c in snapshot.consent_controls)

        if has_controls:
            checks.append(CheckResult(
                check_id="consent_mechanism_detected",
                control_id="DPDP-CONS-001",
                title="Consent Mechanism Detected",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.95,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=100,
                deduction=0,
                description="An affirmative consent mechanism (e.g., checkbox) was detected on the form.",
                impact="Fulfills affirmative opt-in requirements under Section 6(1).",
                recommendation="Maintain accessible and distinct consent controls.",
                verification_method="FORM_CONTROL_INSPECTION",
                evidence_ids=consent_ev_ids,
            ))
        elif has_privacy_link and has_consent_text:
            checks.append(CheckResult(
                check_id="consent_mechanism_detected",
                control_id="DPDP-CONS-001",
                title="Consent Notice Present (No Explicit Control)",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.85,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=70,
                deduction=15,
                description=f"Privacy/consent language was found in page text and {len(privacy_links)} privacy-related link(s) detected, but no explicit consent checkbox or toggle was identified.",
                impact="If personal data is collected via forms, explicit opt-in controls are required under Section 6(1).",
                recommendation="If personal data is collected, provide an explicit opt-in mechanism (unticked checkbox) prior to data submission.",
                verification_method="PAGE_CONTENT_ANALYSIS",
                evidence_ids=consent_ev_ids,
            ))
            score -= 15
        elif has_privacy_link:
            checks.append(CheckResult(
                check_id="consent_mechanism_detected",
                control_id="DPDP-CONS-001",
                title="Privacy Link Detected — No Consent Control",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.80,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=60,
                deduction=20,
                description=f"{len(privacy_links)} privacy-related link(s) detected on page but no affirmative consent mechanism was found.",
                impact="Data submission without distinct consent controls risks non-compliance if personal data is captured.",
                recommendation="Add an explicit opt-in consent control if personal data is collected.",
                verification_method="PAGE_CONTENT_ANALYSIS",
                evidence_ids=consent_ev_ids,
            ))
            score -= 20
        else:
            checks.append(CheckResult(
                check_id="consent_mechanism_detected",
                control_id="DPDP-CONS-001",
                title="Consent Mechanism Missing",
                status=FindingStatus.POTENTIAL_GAP,
                severity="CRITICAL",
                confidence=0.85,
                evidence_type="MISSING",
                points_awarded=30,
                deduction=25,
                description="No explicit consent control (e.g. checkbox, toggle) or privacy policy link was detected on the scanned page.",
                impact="Absence of consent mechanisms prevents lawful processing of personal data under Section 4 and 6.",
                recommendation="Provide an explicit opt-in mechanism prior to collecting personal data.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 25

        # Check 2: affirmative_action (DPDP-CONS-001)
        if has_controls and not pre_ticked:
            checks.append(CheckResult(
                check_id="affirmative_action",
                control_id="DPDP-CONS-001",
                title="Affirmative Opt-in Action",
                status=FindingStatus.PASS,
                severity="CRITICAL",
                confidence=0.95,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=100,
                deduction=0,
                description="Consent control is unticked by default, requiring deliberate affirmative action.",
                impact="Fulfills Section 6(1) requirement for clear affirmative action.",
                recommendation="Continue requiring user-initiated opt-in across all forms.",
                verification_method="FORM_CONTROL_INSPECTION",
                evidence_ids=consent_ev_ids,
            ))
        elif has_controls and pre_ticked:
            checks.append(CheckResult(
                check_id="affirmative_action",
                control_id="DPDP-CONS-001",
                title="Pre-ticked Consent Control Detected",
                status=FindingStatus.POTENTIAL_GAP,
                severity="CRITICAL",
                confidence=0.95,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=20,
                deduction=25,
                description="A consent checkbox was detected in a pre-selected state, which does not constitute valid affirmative consent under Section 6(1).",
                impact="Pre-selected consent controls are legally invalid under Section 6(1), creating severe regulatory exposure under Section 33.",
                recommendation="Ensure consent checkboxes require affirmative, deliberate action from the user and are not pre-selected.",
                verification_method="FORM_CONTROL_INSPECTION",
                evidence_ids=consent_ev_ids,
            ))
            score -= 25
        elif has_privacy_link and has_consent_text:
            checks.append(CheckResult(
                check_id="affirmative_action",
                control_id="DPDP-CONS-001",
                title="Affirmative Action: Page-Level Notice Only",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.80,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=70,
                deduction=10,
                description="Consent-related text is present on the page but no dedicated affirmative opt-in control was identified.",
                impact="Where personal data is submitted via forms, implicit consent is insufficient under Section 6(1).",
                recommendation="If this page collects personal data, add an unticked opt-in checkbox with the consent notice.",
                verification_method="PAGE_CONTENT_ANALYSIS",
                evidence_ids=consent_ev_ids,
            ))
            score -= 10
        else:
            checks.append(CheckResult(
                check_id="affirmative_action",
                control_id="DPDP-CONS-001",
                title="Affirmative Action Unable to Determine",
                status=FindingStatus.UNABLE_TO_DETERMINE,
                severity="HIGH",
                confidence=0.70,
                evidence_type="MISSING",
                points_awarded=50,
                deduction=10,
                description="Unable to evaluate affirmative action: no consent control or privacy notice was detected on this page.",
                impact="Consent controls could not be verified.",
                recommendation="Add an unticked consent checkbox and a clear privacy notice.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 10

        # Check 3: consent_wording_clarity (DPDP-CONS-002)
        all_consent_text = " ".join([c.associated_text for c in snapshot.consent_controls])
        has_clear_wording = (
            any(w in all_consent_text.lower() for w in ["consent", "agree", "accept", "authorize"])
            or has_consent_text
        )
        if has_clear_wording:
            checks.append(CheckResult(
                check_id="consent_wording_clarity",
                control_id="DPDP-CONS-002",
                title="Consent Wording Clarity",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.88,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                deduction=0,
                description="Consent or agreement language was detected in the page content.",
                impact="Promotes informed, unambiguous consent as mandated by Section 6(1).",
                recommendation="Ensure consent text remains easily understandable and prominent.",
                verification_method="TEXT_ANALYSIS",
                evidence_ids=consent_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="consent_wording_clarity",
                control_id="DPDP-CONS-002",
                title="Consent Wording Missing or Vague",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.75,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=60,
                deduction=20,
                description="The scanned page lacks explicit consent language clearly explaining what data principal is agreeing to.",
                impact="Bundled or vague consent is prohibited under Section 6(1).",
                recommendation="Use clear, plain language specifying what data processing activities the user agrees to.",
                verification_method="TEXT_ANALYSIS",
                evidence_ids=consent_ev_ids,
            ))
            score -= 20

        # Check 4: purpose_disclosure (DPDP-CONS-002)
        has_purpose_in_consent = (
            bool(PURPOSE_RE.search(all_consent_text))
            or any(e.category in ("purpose_limitation", "purpose") for e in evidence)
            or bool(PURPOSE_RE.search(all_visible_text))
        )
        if has_purpose_in_consent:
            checks.append(CheckResult(
                check_id="purpose_disclosure",
                control_id="DPDP-CONS-002",
                title="Purpose Disclosed with Consent",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.90,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                deduction=0,
                description="Processing purpose is identified alongside the consent notice.",
                impact="Fulfills Section 5(1) itemised disclosure requirements.",
                recommendation="Ensure specified purpose remains synchronized with actual data use.",
                verification_method="TEXT_ANALYSIS",
                evidence_ids=consent_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="purpose_disclosure",
                control_id="DPDP-CONS-002",
                title="Purpose Undisclosed with Consent",
                status=FindingStatus.POTENTIAL_GAP,
                severity="HIGH",
                confidence=0.75,
                evidence_type="MISSING",
                points_awarded=50,
                deduction=15,
                description="The consent mechanism does not explicitly specify the purpose of collection.",
                impact="Failure to disclose purpose invalidates consent under Section 6(1).",
                recommendation="State the exact purpose of data collection at the time of seeking consent.",
                verification_method="TEXT_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 15

        # Check 5: withdrawal_information (DPDP-CONS-003)
        has_withdrawal_notice = bool(WITHDRAWAL_RE.search(all_visible_text))
        for ptext in snapshot.linked_privacy_texts:
            if WITHDRAWAL_RE.search(ptext):
                has_withdrawal_notice = True
                break

        if has_withdrawal_notice:
            withdrawal_ev = [e.id for e in evidence if WITHDRAWAL_RE.search(e.original_text)]
            checks.append(CheckResult(
                check_id="withdrawal_information",
                control_id="DPDP-CONS-003",
                title="Consent Withdrawal Information",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.90,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                deduction=0,
                description="Information regarding the right to withdraw consent was detected in the visible content.",
                impact="Fulfills Section 6(4) statutory requirement for data principal withdrawal rights.",
                recommendation="Ensure the withdrawal procedure is as easy as granting consent.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=withdrawal_ev or consent_ev_ids,
            ))
        elif has_privacy_text or has_privacy_link:
            checks.append(CheckResult(
                check_id="withdrawal_information",
                control_id="DPDP-CONS-003",
                title="Withdrawal Information: Not Explicitly Stated",
                status=FindingStatus.UNABLE_TO_DETERMINE,
                severity="HIGH",
                confidence=0.75,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=65,
                deduction=10,
                requires_human_review=True,
                description="A privacy policy or related link is present, but an explicit withdrawal-of-consent statement could not be identified on the scanned page.",
                impact="Under Section 6(4), the ease of withdrawal must be comparable to that of giving consent.",
                recommendation="Explicitly state the right to withdraw consent and provide a clear mechanism to do so.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=consent_ev_ids,
            ))
            score -= 10
        else:
            checks.append(CheckResult(
                check_id="withdrawal_information",
                control_id="DPDP-CONS-003",
                title="Consent Withdrawal Information Undetected",
                status=FindingStatus.UNABLE_TO_DETERMINE,
                severity="HIGH",
                confidence=0.80,
                evidence_type="MISSING",
                points_awarded=40,
                deduction=15,
                description="No explicit statement informing data principals of their right to withdraw consent was detected on this page.",
                impact="Failure to enable and disclose consent withdrawal violates Section 6(4).",
                recommendation="Inform data principals of their right to withdraw consent with comparable ease to granting it.",
                verification_method="AUTOMATED_ANALYSIS",
                evidence_ids=[],
            ))
            score -= 15

        final_score = max(0, min(100, score))
        final_status = (
            FindingStatus.PASS if final_score >= 80 and not pre_ticked
            else FindingStatus.POTENTIAL_GAP if any(c.status == FindingStatus.POTENTIAL_GAP for c in checks)
            else FindingStatus.UNABLE_TO_DETERMINE
        )

        return EngineEvaluationResult(
            category=ComplianceCategory.CONSENT,
            status=final_status,
            score=final_score,
            checks=checks,
        )
