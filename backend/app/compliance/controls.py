"""Regulatory Control Registry and Versioning Service for DPDP Self-Check Platform.

Maps all assessment controls to the official Digital Personal Data Protection Act, 2023
(DPDP Act 2023) and associated rules notified by MeitY, Government of India.
"""
from datetime import date, datetime
from enum import Enum
from typing import Dict, List, Optional, Set
from pydantic import BaseModel, Field


class ControlCategory(str, Enum):
    NOTICE_TRANSPARENCY = "Notice & Transparency"
    CONSENT = "Consent"
    PURPOSE_LIMITATION = "Purpose Limitation"
    DATA_MINIMISATION = "Data Minimisation"
    RETENTION = "Retention"
    DATA_PRINCIPAL_RIGHTS = "Data Principal Rights"
    GRIEVANCE_REDRESSAL = "Grievance Redressal"
    SECURITY_SAFEGUARDS = "Security Safeguards"
    BREACH_READINESS = "Personal Data Breach Readiness"
    CHILDRENS_DATA = "Children's Data"
    PROCESSOR_GOVERNANCE = "Processor / Third-Party Governance"
    SIGNIFICANT_DATA_FIDUCIARY = "Significant Data Fiduciary Applicability"
    ORGANISATIONAL_GOVERNANCE = "Organisational Governance"


class AssessmentStatus(str, Enum):
    PASS = "PASS"
    POTENTIAL_GAP = "POTENTIAL_GAP"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    UNABLE_TO_DETERMINE = "UNABLE_TO_DETERMINE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_ASSESSED = "NOT_ASSESSED"


class EvidenceClassification(str, Enum):
    AUTOMATED_OBSERVATION = "AUTOMATED_OBSERVATION"
    WEBSITE_DECLARATION = "WEBSITE_DECLARATION"
    ORGANISATION_DECLARATION = "ORGANISATION_DECLARATION"
    TECHNICAL_VERIFICATION = "TECHNICAL_VERIFICATION"
    USER_INPUT = "USER_INPUT"
    INFERRED = "INFERRED"
    MISSING = "MISSING"


class ControlSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFORMATIONAL = "INFORMATIONAL"


class ControlDefinition(BaseModel):
    control_id: str
    category: ControlCategory
    title: str
    regulation: str = "Digital Personal Data Protection Act, 2023"
    provision: str
    requirement: str
    severity: ControlSeverity = ControlSeverity.HIGH
    evidence_types: List[EvidenceClassification] = Field(default_factory=list)
    effective_from: Optional[str] = "2023-08-11"
    effective_to: Optional[str] = None
    legal_version: str = "DPDP Act 2023 v1.0"
    automated_test: bool = True
    requires_organisation_input: bool = False
    remediation: str = ""


# Master list of all authoritative regulatory controls under DPDP Act 2023
REGULATORY_CONTROLS: List[ControlDefinition] = [
    # 1. Notice & Transparency (Section 5)
    ControlDefinition(
        control_id="DPDP-NOTC-001",
        category=ControlCategory.NOTICE_TRANSPARENCY,
        title="Privacy Notice Accessibility & Itemised Disclosure",
        provision="Section 5(1)",
        requirement="Before or at the time of seeking consent, data fiduciaries must present an itemised notice containing personal data collected, specific processing purposes, and principal rights.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.AUTOMATED_OBSERVATION],
        remediation="Provide an easily accessible privacy notice on all data collection pages itemising collected data and purposes.",
    ),
    ControlDefinition(
        control_id="DPDP-NOTC-002",
        category=ControlCategory.NOTICE_TRANSPARENCY,
        title="Multilingual Notice & Eighth Schedule Language Option",
        provision="Section 5(3)",
        requirement="The Data Principal shall have the option to access the privacy notice in English or any of the 22 languages specified in the Eighth Schedule to the Constitution of India.",
        severity=ControlSeverity.MEDIUM,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.ORGANISATION_DECLARATION],
        requires_organisation_input=True,
        remediation="Support language selection allowing data principals to review notice in their preferred Eighth Schedule language.",
    ),

    # 2. Consent (Section 6)
    ControlDefinition(
        control_id="DPDP-CONS-001",
        category=ControlCategory.CONSENT,
        title="Affirmative, Unambiguous & Specific Consent Mechanism",
        provision="Section 6(1)",
        requirement="Consent must be free, specific, informed, unconditional, and unambiguous with clear affirmative action (unticked controls by default).",
        severity=ControlSeverity.CRITICAL,
        evidence_types=[EvidenceClassification.AUTOMATED_OBSERVATION, EvidenceClassification.TECHNICAL_VERIFICATION],
        remediation="Use distinct, unticked checkboxes or explicit toggles requiring deliberate affirmative opt-in by the user.",
    ),
    ControlDefinition(
        control_id="DPDP-CONS-002",
        category=ControlCategory.CONSENT,
        title="Unbundled & Unconditional Consent",
        provision="Section 6(1) & 6(2)",
        requirement="Consent shall be limited to personal data necessary for the specified purpose. Access to services must not be conditioned on consenting to non-essential processing.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.AUTOMATED_OBSERVATION, EvidenceClassification.WEBSITE_DECLARATION],
        remediation="Separate mandatory service terms from optional marketing/analytics consent checkboxes.",
    ),
    ControlDefinition(
        control_id="DPDP-CONS-003",
        category=ControlCategory.CONSENT,
        title="Consent Withdrawal Information & Comparable Ease",
        provision="Section 6(4)",
        requirement="The Data Principal shall have the right to withdraw consent at any time, with ease of withdrawal comparable to that of giving consent.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.ORGANISATION_DECLARATION],
        remediation="Disclose clear instructions on how users can easily withdraw consent via account settings or privacy requests.",
    ),

    # 3. Purpose Limitation (Section 6)
    ControlDefinition(
        control_id="DPDP-PURP-001",
        category=ControlCategory.PURPOSE_LIMITATION,
        title="Declared Processing Purpose Specificity",
        provision="Section 6(1)",
        requirement="Personal data shall be processed solely for the specified purpose for which the Data Principal provided consent or as permitted by law.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.AUTOMATED_OBSERVATION],
        remediation="Clearly specify explicit, legitimate purposes for each category of collected data instead of vague catch-all statements.",
    ),

    # 4. Data Minimisation (Section 6)
    ControlDefinition(
        control_id="DPDP-MINM-001",
        category=ControlCategory.DATA_MINIMISATION,
        title="Necessity & Proportionality of Collected Data",
        provision="Section 6(1)",
        requirement="Only personal data strictly necessary for the declared processing purpose should be gathered.",
        severity=ControlSeverity.MEDIUM,
        evidence_types=[EvidenceClassification.AUTOMATED_OBSERVATION, EvidenceClassification.INFERRED],
        remediation="Review data collection forms and eliminate unnecessary or disproportionate fields (e.g., government IDs for simple signups).",
    ),

    # 5. Retention & Erasure (Section 8)
    ControlDefinition(
        control_id="DPDP-RETN-001",
        category=ControlCategory.RETENTION,
        title="Data Retention Schedule & Erasure Disclosure",
        provision="Section 8(7)",
        requirement="A Data Fiduciary must erase personal data upon the Data Principal withdrawing consent or as soon as it is reasonable to assume that the specified purpose is no longer being served.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.ORGANISATION_DECLARATION],
        remediation="Formulate and publish objective data retention timeframes and automated deletion triggers in privacy disclosures.",
    ),
    ControlDefinition(
        control_id="DPDP-RETN-002",
        category=ControlCategory.RETENTION,
        title="Definite Erasure Implementation & Backend Enforcement",
        provision="Section 8(7)(a)",
        requirement="Backend systems and data stores must technically enforce erasure or anonymisation when retention criteria are reached.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.ORGANISATION_DECLARATION, EvidenceClassification.TECHNICAL_VERIFICATION],
        requires_organisation_input=True,
        remediation="Verify operational data deletion jobs, database retention TTLs, and audit logs for automated data disposal.",
    ),

    # 6. Data Principal Rights (Sections 11, 12, 13)
    ControlDefinition(
        control_id="DPDP-RGHT-001",
        category=ControlCategory.DATA_PRINCIPAL_RIGHTS,
        title="Right to Information, Correction & Erasure",
        provision="Section 11 & 12",
        requirement="Data Principals have statutory rights to obtain a summary of personal data processed, identities of third parties shared with, correction, completion, updating, and erasure.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.ORGANISATION_DECLARATION],
        remediation="Establish an accessible portal, form, or email channel enabling data principals to submit rights requests.",
    ),
    ControlDefinition(
        control_id="DPDP-RGHT-002",
        category=ControlCategory.DATA_PRINCIPAL_RIGHTS,
        title="Right of Nomination",
        provision="Section 14",
        requirement="Data Principals must be provided the right to nominate any other individual to exercise rights on their behalf in the event of death or incapacity.",
        severity=ControlSeverity.MEDIUM,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.ORGANISATION_DECLARATION],
        requires_organisation_input=True,
        remediation="Incorporate a nomination workflow in user account or privacy management portals.",
    ),

    # 7. Grievance Redressal (Section 8 & 13)
    ControlDefinition(
        control_id="DPDP-GRIEV-001",
        category=ControlCategory.GRIEVANCE_REDRESSAL,
        title="Grievance Redressal Mechanism & Officer Contact",
        provision="Section 8(9) & 13",
        requirement="Data Fiduciaries must establish an accessible grievance redressal mechanism and publish the contact details of the Grievance Officer or authorized liaison.",
        severity=ControlSeverity.CRITICAL,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.AUTOMATED_OBSERVATION],
        remediation="Publish the official name, email address, physical address, and grievance escalation procedure prominently.",
    ),

    # 8. Security Safeguards (Section 8)
    ControlDefinition(
        control_id="DPDP-SECU-001",
        category=ControlCategory.SECURITY_SAFEGUARDS,
        title="Reasonable Security Safeguards to Prevent Breaches",
        provision="Section 8(5)",
        requirement="A Data Fiduciary must implement reasonable security safeguards, including encryption in transit and at rest, access controls, and vulnerability management.",
        severity=ControlSeverity.CRITICAL,
        evidence_types=[EvidenceClassification.TECHNICAL_VERIFICATION, EvidenceClassification.ORGANISATION_DECLARATION],
        requires_organisation_input=True,
        remediation="Enforce TLS 1.3/1.2 on all endpoints, maintain encryption at rest, and schedule periodic vulnerability assessments.",
    ),

    # 9. Personal Data Breach Readiness (Section 8)
    ControlDefinition(
        control_id="DPDP-BRCH-001",
        category=ControlCategory.BREACH_READINESS,
        title="Personal Data Breach Incident Response & Notification Plan",
        provision="Section 8(6)",
        requirement="In the event of a personal data breach, the Data Fiduciary must notify the Data Protection Board of India and each affected Data Principal in the prescribed form and manner.",
        severity=ControlSeverity.CRITICAL,
        evidence_types=[EvidenceClassification.ORGANISATION_DECLARATION],
        requires_organisation_input=True,
        remediation="Draft an Incident Response Plan with defined timelines and protocol to notify the Board and affected users.",
    ),

    # 10. Children's Data (Section 9)
    ControlDefinition(
        control_id="DPDP-CHLD-001",
        category=ControlCategory.CHILDRENS_DATA,
        title="Verifiable Parental Consent & Prohibition on Tracking",
        provision="Section 9(1) & 9(3)",
        requirement="Before processing personal data of a child (under 18) or person with disability, obtain verifiable parental consent. Do not undertake tracking, behavioural monitoring, or targeted advertising directed at children.",
        severity=ControlSeverity.CRITICAL,
        evidence_types=[EvidenceClassification.ORGANISATION_DECLARATION, EvidenceClassification.WEBSITE_DECLARATION],
        requires_organisation_input=True,
        remediation="Deploy age gating and verifiable parental consent if services are accessible to or targeted at minors.",
    ),

    # 11. Processor / Third-Party Governance (Section 8)
    ControlDefinition(
        control_id="DPDP-PROC-001",
        category=ControlCategory.PROCESSOR_GOVERNANCE,
        title="Data Processor Engagement under Valid Contract",
        provision="Section 8(2)",
        requirement="A Data Fiduciary may engage, appoint, use or involve a Data Processor only under a valid contract ensuring processing solely on behalf of the fiduciary.",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.WEBSITE_DECLARATION, EvidenceClassification.ORGANISATION_DECLARATION],
        requires_organisation_input=True,
        remediation="Execute Data Processing Agreements (DPAs) incorporating DPDP security obligations with all cloud and analytics vendors.",
    ),

    # 12. Significant Data Fiduciary Applicability (Section 10)
    ControlDefinition(
        control_id="DPDP-SDF-001",
        category=ControlCategory.SIGNIFICANT_DATA_FIDUCIARY,
        title="Significant Data Fiduciary (SDF) Governance Readiness",
        provision="Section 10(1) & 10(2)",
        requirement="Entities designated as Significant Data Fiduciaries must appoint a resident DPO, appoint an independent data auditor, and conduct periodic Data Protection Impact Assessments (DPIAs).",
        severity=ControlSeverity.HIGH,
        evidence_types=[EvidenceClassification.ORGANISATION_DECLARATION],
        effective_from="2024-01-01",
        requires_organisation_input=True,
        remediation="Conduct a threshold evaluation based on volume and sensitivity of personal data to determine SDF preparedness.",
    ),

    # 13. Organisational Governance (Section 8)
    ControlDefinition(
        control_id="DPDP-GOVN-001",
        category=ControlCategory.ORGANISATIONAL_GOVERNANCE,
        title="Fiduciary Accountability & Staff Training",
        provision="Section 8(1)",
        requirement="The Data Fiduciary is responsible for complying with the provisions of the Act for any processing undertaken by it or on its behalf.",
        severity=ControlSeverity.MEDIUM,
        evidence_types=[EvidenceClassification.ORGANISATION_DECLARATION],
        requires_organisation_input=True,
        remediation="Establish an internal personal data protection policy and mandate regular employee privacy training.",
    ),
]


class RegulatoryVersionService:
    """Evaluates whether legal provisions are active based on the assessment date."""

    @staticmethod
    def get_effective_controls(
        assessment_date_str: Optional[str] = None,
    ) -> List[ControlDefinition]:
        """Filters regulatory controls based on configured assessment date."""
        target_date = date.today()
        if assessment_date_str:
            try:
                target_date = datetime.strptime(assessment_date_str, "%Y-%m-%d").date()
            except ValueError:
                pass

        effective: List[ControlDefinition] = []
        for ctrl in REGULATORY_CONTROLS:
            if ctrl.effective_from:
                from_date = datetime.strptime(ctrl.effective_from, "%Y-%m-%d").date()
                if target_date < from_date:
                    continue  # Not yet effective on assessment date
            if ctrl.effective_to:
                to_date = datetime.strptime(ctrl.effective_to, "%Y-%m-%d").date()
                if target_date > to_date:
                    continue  # Expired / superseded version
            effective.append(ctrl)

        return effective

    @staticmethod
    def get_control_by_id(control_id: str) -> Optional[ControlDefinition]:
        """Looks up a control definition by ID."""
        for c in REGULATORY_CONTROLS:
            if c.control_id == control_id:
                return c
        return None
