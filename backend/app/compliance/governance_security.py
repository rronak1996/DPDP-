"""Compliance evaluation engines for Security Safeguards, Breach Readiness, Children's Data,
Processor Governance, Significant Data Fiduciary (SDF), and Organisational Governance under DPDP Act 2023.
"""
import re
from typing import List, Optional
from app.models.finding import FindingStatus
from app.compliance.base import ComplianceEngine, EngineEvaluationResult, CheckResult
from app.compliance.controls import ControlCategory, AssessmentStatus
from app.compliance.applicability import OrganisationProfile
from app.evidence.models import EvidenceItem
from app.pii.models import ClassifiedField
from app.scanner.models import PageSnapshot

# Compiled detection regexes
ENCRYPTION_RE = re.compile(r"\b(encryption|aes[- ]?256|tls|ssl|https|security safeguards|access control|two[- ]factor|mfa|firewall|iso\s?27001|soc\s?2)\b", re.I)
BREACH_RE = re.compile(r"\b(data breach|security incident|incident response|notify.*breach|cert[- ]in|data protection board|unauthorized access|promptly inform)\b", re.I)
CHILDREN_RE = re.compile(r"\b(child|children|minor|under (?:18|16|13)|parental consent|verifiable consent|guardian|age verification)\b", re.I)
PROCESSOR_RE = re.compile(r"\b(processor|third[- ]party|service provider|vendor|sub[- ]processor|data processing agreement|dpa|contractual obligations)\b", re.I)
DPO_RE = re.compile(r"\b(data protection officer|dpo|independent auditor|audit|dpia|data protection impact assessment)\b", re.I)
TRAINING_RE = re.compile(r"\b(employee training|staff awareness|internal policy|privacy governance|fiduciary accountability)\b", re.I)


class SecuritySafeguardsAssessment(ComplianceEngine):
    category = "Security Safeguards"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        secu_ev = [e for e in evidence if e.control_id == "DPDP-SECU-001" or e.category in ("security_safeguards", "security")]
        secu_ev_ids = [e.id for e in secu_ev]

        url_lower = snapshot.url.lower()
        is_https = url_lower.startswith("https://")

        all_text = snapshot.get_all_visible_text()
        has_encryption_claim = bool(ENCRYPTION_RE.search(all_text))
        for ptext in snapshot.linked_privacy_texts:
            if ENCRYPTION_RE.search(ptext):
                has_encryption_claim = True
                break

        # Check 1: DPDP-SECU-001 Reasonable Security Safeguards
        if not is_https:
            checks.append(CheckResult(
                check_id="security_transport_encryption",
                control_id="DPDP-SECU-001",
                title="Insecure Transport Protocol (Missing TLS/HTTPS)",
                status=FindingStatus.POTENTIAL_GAP,
                severity="CRITICAL",
                confidence=1.0,
                evidence_type="TECHNICAL_VERIFICATION",
                points_awarded=0,
                description="The website is served over plaintext HTTP. All transmitted personal data and form inputs are vulnerable to interception.",
                impact="Direct violation of Section 8(5) reasonable security safeguards, exposing the organisation to regulatory enforcement.",
                recommendation="Enforce TLS 1.3/1.2 across all endpoints with mandatory HTTPS redirection and HSTS headers.",
                verification_method="NETWORK_SCAN",
                evidence_ids=secu_ev_ids,
            ))
            score = 0
        elif has_encryption_claim:
            checks.append(CheckResult(
                check_id="security_safeguards_evidenced",
                control_id="DPDP-SECU-001",
                title="Reasonable Security Safeguards Declared & Transport Secured",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.88,
                evidence_type="TECHNICAL_VERIFICATION",
                points_awarded=100,
                description="Transport layer security (HTTPS) is verified, and published privacy disclosures articulate technical security safeguards and access controls.",
                impact="Demonstrates documented technical baseline conforming to Section 8(5) statutory requirements.",
                recommendation="Maintain continuous vulnerability scanning and verify database-level encryption at rest.",
                verification_method="AUTOMATED_AND_POLICY_ANALYSIS",
                evidence_ids=secu_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="security_internal_controls_review",
                control_id="DPDP-SECU-001",
                title="Transport Secured — Internal Safeguards Review Required",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="HIGH",
                confidence=0.75,
                evidence_type="AUTOMATED_OBSERVATION",
                points_awarded=75,
                requires_human_review=True,
                description="HTTPS transport encryption is active, but published policies lack explicit statements on encryption at rest, access control, or security audit standards.",
                impact="Internal controls (storage encryption, RBAC, key management) cannot be verified via public website inspection alone.",
                recommendation="Conduct an internal controls assessment and document reasonable security measures implemented under Section 8(5).",
                verification_method="TECHNICAL_OBSERVATION",
                evidence_ids=secu_ev_ids,
            ))
            score = 75

        engine_status = FindingStatus.PASS if score >= 80 else (FindingStatus.POTENTIAL_GAP if score < 50 else FindingStatus.REVIEW_REQUIRED)
        return EngineEvaluationResult(
            category=self.category,
            status=engine_status,
            score=score,
            checks=checks,
        )


class BreachReadinessAssessment(ComplianceEngine):
    category = "Personal Data Breach Readiness"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []
        score = 100

        brch_ev = [e for e in evidence if e.control_id == "DPDP-BRCH-001" or e.category in ("breach_readiness", "security")]
        brch_ev_ids = [e.id for e in brch_ev]

        all_text = snapshot.get_all_visible_text()
        has_breach_mention = bool(BREACH_RE.search(all_text))
        for ptext in snapshot.linked_privacy_texts:
            if BREACH_RE.search(ptext):
                has_breach_mention = True
                break

        # Check 1: DPDP-BRCH-001 Breach Notification Readiness
        if has_breach_mention:
            checks.append(CheckResult(
                check_id="breach_notification_policy",
                control_id="DPDP-BRCH-001",
                title="Data Breach Protocol Formally Disclosed",
                status=FindingStatus.PASS,
                severity="CRITICAL",
                confidence=0.85,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description="Published disclosures reference incident reporting and obligations to inform affected parties in the event of a personal data breach.",
                impact="Supports operational readiness required under Section 8(6) to notify the Data Protection Board and affected principals.",
                recommendation="Ensure operational Incident Response Playbooks reflect statutory DPDP Board reporting forms and timelines.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=brch_ev_ids,
            ))
        else:
            checks.append(CheckResult(
                check_id="breach_notification_policy",
                control_id="DPDP-BRCH-001",
                title="Personal Data Breach Response Plan Verification Required",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="CRITICAL",
                confidence=0.70,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=60,
                requires_human_review=True,
                description="No public statements regarding breach response or regulatory notification protocols were detected. Section 8(6) mandates notifying the Data Protection Board of India and each affected Data Principal.",
                impact="Unpreparedness for breach notification risks severe penalties under Section 33 (up to ₹250 Crore for failure to take reasonable security safeguards to prevent personal data breach).",
                recommendation="Document and test an Incident Response Plan defining escalation pathways and statutory notice procedures for DPBI and data principals.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=brch_ev_ids,
            ))
            score = 60

        return EngineEvaluationResult(
            category=self.category,
            status=FindingStatus.PASS if score >= 80 else FindingStatus.REVIEW_REQUIRED,
            score=score,
            checks=checks,
        )


class ChildrenDataAssessment(ComplianceEngine):
    category = "Children's Data"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []

        chld_ev = [e for e in evidence if e.control_id == "DPDP-CHLD-001" or e.category in ("childrens_data", "children")]
        chld_ev_ids = [e.id for e in chld_ev]

        all_text = snapshot.get_all_visible_text()
        has_children_mention = bool(CHILDREN_RE.search(all_text))
        for ptext in snapshot.linked_privacy_texts:
            if CHILDREN_RE.search(ptext):
                has_children_mention = True
                break

        # Check applicability via profile
        org_targets_children = profile.targets_children if profile else False
        org_processes_children = profile.processes_children_data if profile else False

        if not org_targets_children and not org_processes_children and not has_children_mention:
            checks.append(CheckResult(
                check_id="children_data_applicability",
                control_id="DPDP-CHLD-001",
                title="Children's Data Protection Not Applicable",
                status=FindingStatus.NOT_APPLICABLE,
                severity="CRITICAL",
                confidence=0.90,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=100,
                description="Organisation profile and public web surface indicate services are intended for general adult audiences with no intentional processing of children's data.",
                recommendation="Maintain age terms in terms of service and update controls if service audience expands to minors.",
                verification_method="PROFILE_AND_CONTENT_ANALYSIS",
                evidence_ids=chld_ev_ids,
            ))
            return EngineEvaluationResult(
                category=self.category,
                status=FindingStatus.NOT_APPLICABLE,
                score=100,
                checks=checks,
            )

        if has_children_mention and (org_targets_children or org_processes_children):
            checks.append(CheckResult(
                check_id="children_parental_consent_gate",
                control_id="DPDP-CHLD-001",
                title="Children's Data Processing Review & Parental Consent Gate",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="CRITICAL",
                confidence=0.85,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=65,
                requires_human_review=True,
                description="References to children or minors were identified on the service. Section 9 mandates verifiable parental consent and strictly prohibits behavioural tracking or targeted ads directed at children.",
                impact="Non-compliance with Section 9 carries maximum statutory penalties under the Schedule of the DPDP Act.",
                recommendation="Deploy age-verification gateways and verifiable parental consent flows before onboarding minors.",
                verification_method="CONTENT_ANALYSIS",
                evidence_ids=chld_ev_ids,
            ))
            score = 65
        else:
            checks.append(CheckResult(
                check_id="children_data_clause_present",
                control_id="DPDP-CHLD-001",
                title="Minors' Processing Restriction Declared in Policy",
                status=FindingStatus.PASS,
                severity="CRITICAL",
                confidence=0.88,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description="Published privacy policy explicitly addresses age limits and restricts personal data submission by minors under 18.",
                recommendation="Ensure registration workflows prevent underage registration without guardian consent.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=chld_ev_ids,
            ))
            score = 100

        return EngineEvaluationResult(
            category=self.category,
            status=FindingStatus.PASS if score >= 80 else FindingStatus.REVIEW_REQUIRED,
            score=score,
            checks=checks,
        )


class ProcessorGovernanceAssessment(ComplianceEngine):
    category = "Processor / Third-Party Governance"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []

        proc_ev = [e for e in evidence if e.control_id == "DPDP-PROC-001" or e.category in ("processor_governance", "processor")]
        proc_ev_ids = [e.id for e in proc_ev]

        all_text = snapshot.get_all_visible_text()
        has_processor_mention = bool(PROCESSOR_RE.search(all_text))
        for ptext in snapshot.linked_privacy_texts:
            if PROCESSOR_RE.search(ptext):
                has_processor_mention = True
                break

        # Check external scripts/trackers
        external_domains = set()
        scripts = getattr(snapshot, "scripts", [])
        for script in scripts:
            src = getattr(script, "src", "") or ""
            if src.startswith("http") and not snapshot.url.split("/")[2] in src:
                external_domains.add(src.split("/")[2])

        uses_processors = profile.uses_third_party_processors if profile else True
        if not uses_processors and len(external_domains) == 0:
            checks.append(CheckResult(
                check_id="processor_not_applicable",
                control_id="DPDP-PROC-001",
                title="No External Data Processors Declared",
                status=FindingStatus.NOT_APPLICABLE,
                severity="HIGH",
                confidence=0.90,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=100,
                description="Organisation profile states no third-party data processors or vendors are engaged for personal data processing.",
                recommendation="Review vendor onboarding policies whenever third-party cloud or SaaS tooling is introduced.",
                verification_method="PROFILE_ANALYSIS",
                evidence_ids=proc_ev_ids,
            ))
            return EngineEvaluationResult(
                category=self.category,
                status=FindingStatus.NOT_APPLICABLE,
                score=100,
                checks=checks,
            )

        if has_processor_mention:
            checks.append(CheckResult(
                check_id="processor_governance_disclosed",
                control_id="DPDP-PROC-001",
                title="Processor Engagement & Data Sharing Disclosed",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.88,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description="Published privacy policy identifies third-party processors/vendors and articulates data processing boundaries.",
                impact="Fulfills disclosure transparency under Section 8(2) and Section 5(1).",
                recommendation="Verify that formal Data Processing Agreements (DPAs) with statutory DPDP clauses are executed with all vendors.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=proc_ev_ids,
            ))
            score = 100
        else:
            checks.append(CheckResult(
                check_id="processor_contractual_review",
                control_id="DPDP-PROC-001",
                title="Data Processor Contractual Oversight Verification Required",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="HIGH",
                confidence=0.72,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=65,
                requires_human_review=True,
                description=f"Third-party assets/scripts were detected ({len(external_domains)} domain(s)), but policy statements on processor obligations and contracts require verification.",
                impact="Data Fiduciaries remain directly liable under Section 8(1) for all processing carried out by processors on their behalf.",
                recommendation="Review all vendor contracts to confirm binding clauses limiting processing strictly to designated instructions.",
                verification_method="TECHNICAL_AND_POLICY_ANALYSIS",
                evidence_ids=proc_ev_ids,
            ))
            score = 65

        return EngineEvaluationResult(
            category=self.category,
            status=FindingStatus.PASS if score >= 80 else FindingStatus.REVIEW_REQUIRED,
            score=score,
            checks=checks,
        )


class SignificantDataFiduciaryAssessment(ComplianceEngine):
    category = "Significant Data Fiduciary Applicability"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []

        sdf_ev = [e for e in evidence if e.control_id == "DPDP-SDF-001" or e.category in ("significant_data_fiduciary", "sdf")]
        sdf_ev_ids = [e.id for e in sdf_ev]

        is_sdf = profile.is_significant_data_fiduciary if profile else False
        is_large_scale = (profile.approx_data_principals in ("100k_to_1m", "over_1m")) if profile else False

        if not is_sdf and not is_large_scale:
            checks.append(CheckResult(
                check_id="sdf_not_applicable",
                control_id="DPDP-SDF-001",
                title="Significant Data Fiduciary Obligations Not Applicable",
                status=FindingStatus.NOT_APPLICABLE,
                severity="HIGH",
                confidence=0.92,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=100,
                description="The organisation currently does not meet the volume or sensitivity thresholds triggering designation as a Significant Data Fiduciary under Section 10.",
                recommendation="Periodically monitor processing volume and sensitive categories as Central Government notifications are published.",
                verification_method="PROFILE_EVALUATION",
                evidence_ids=sdf_ev_ids,
            ))
            return EngineEvaluationResult(
                category=self.category,
                status=FindingStatus.NOT_APPLICABLE,
                score=100,
                checks=checks,
            )

        # If SDF applies:
        all_text = snapshot.get_all_visible_text()
        has_sdf_governance = bool(DPO_RE.search(all_text))
        for ptext in snapshot.linked_privacy_texts:
            if DPO_RE.search(ptext):
                has_sdf_governance = True
                break

        if has_sdf_governance:
            checks.append(CheckResult(
                check_id="sdf_governance_disclosed",
                control_id="DPDP-SDF-001",
                title="Significant Data Fiduciary Governance Disclosed",
                status=FindingStatus.PASS,
                severity="HIGH",
                confidence=0.85,
                evidence_type="WEBSITE_DECLARATION",
                points_awarded=100,
                description="Public disclosures identify Data Protection Officer (DPO) and audit governance mechanisms conforming to Section 10.",
                recommendation="Maintain periodic Data Protection Impact Assessments (DPIA) and independent data audits.",
                verification_method="POLICY_TEXT_ANALYSIS",
                evidence_ids=sdf_ev_ids,
            ))
            score = 100
        else:
            checks.append(CheckResult(
                check_id="sdf_governance_review",
                control_id="DPDP-SDF-001",
                title="SDF Mandatory Governance Measures Review Required",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="HIGH",
                confidence=0.75,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=60,
                requires_human_review=True,
                description="Section 10 mandates that Significant Data Fiduciaries appoint a resident DPO, conduct DPIAs, and appoint an independent data auditor.",
                impact="Heightened statutory oversight and compliance obligations apply to designated entities.",
                recommendation="Formalize appointment of a resident DPO and schedule annual independent DPDP audits.",
                verification_method="ORGANISATION_AUDIT",
                evidence_ids=sdf_ev_ids,
            ))
            score = 60

        return EngineEvaluationResult(
            category=self.category,
            status=FindingStatus.PASS if score >= 80 else FindingStatus.REVIEW_REQUIRED,
            score=score,
            checks=checks,
        )


class OrganisationalGovernanceAssessment(ComplianceEngine):
    category = "Organisational Governance"

    def evaluate(
        self,
        evidence: List[EvidenceItem],
        fields: List[ClassifiedField],
        snapshot: PageSnapshot,
        profile: Optional[OrganisationProfile] = None,
    ) -> EngineEvaluationResult:
        checks: List[CheckResult] = []

        govn_ev = [e for e in evidence if e.control_id == "DPDP-GOVN-001" or e.category in ("organisational_governance", "governance")]
        govn_ev_ids = [e.id for e in govn_ev]

        all_text = snapshot.get_all_visible_text()
        has_training = bool(TRAINING_RE.search(all_text))
        for ptext in snapshot.linked_privacy_texts:
            if TRAINING_RE.search(ptext):
                has_training = True
                break

        has_officer = profile.has_dpo_or_officer if profile else False

        if has_training or has_officer:
            checks.append(CheckResult(
                check_id="organisational_governance_evidenced",
                control_id="DPDP-GOVN-001",
                title="Organisational Accountability & Privacy Governance Established",
                status=FindingStatus.PASS,
                severity="MEDIUM",
                confidence=0.85,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=100,
                description="Organisational privacy roles and accountability commitments are documented conforming to Section 8(1).",
                recommendation="Conduct recurring refresher training for personnel handling personal data.",
                verification_method="DECLARATION_ANALYSIS",
                evidence_ids=govn_ev_ids,
            ))
            score = 100
        else:
            checks.append(CheckResult(
                check_id="organisational_governance_internal_review",
                control_id="DPDP-GOVN-001",
                title="Internal Governance & Staff Training Attestation Required",
                status=FindingStatus.REVIEW_REQUIRED,
                severity="MEDIUM",
                confidence=0.70,
                evidence_type="ORGANISATION_DECLARATION",
                points_awarded=70,
                requires_human_review=True,
                description="Under Section 8(1), the Data Fiduciary is responsible for compliance across all processing. Internal privacy training and operational protocols require internal attestation.",
                impact="Organisational controls ensure privacy principles are practiced across engineering and customer support operations.",
                recommendation="Document internal personal data handling guidelines and mandate periodic staff training.",
                verification_method="INTERNAL_REVIEW",
                evidence_ids=govn_ev_ids,
            ))
            score = 70

        return EngineEvaluationResult(
            category=self.category,
            status=FindingStatus.PASS if score >= 80 else FindingStatus.REVIEW_REQUIRED,
            score=score,
            checks=checks,
        )
