"""Applicability Engine determining which DPDP controls apply based on organisation profile."""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from app.compliance.controls import (
    ControlDefinition,
    ControlCategory,
    AssessmentStatus,
    RegulatoryVersionService,
)


class OrganisationProfile(BaseModel):
    org_name: str = "Target Organisation"
    industry: str = "General"
    nature_of_business: str = "Online Services"
    approx_data_principals: str = "under_100k"  # under_10k, 10k_to_100k, 100k_to_1m, over_1m
    processes_children_data: bool = False
    targets_children: bool = False
    processes_high_impact_data: bool = False  # financial, health, biometrics, government id
    uses_consent: bool = True
    uses_other_lawful_grounds: bool = False
    uses_third_party_processors: bool = True
    shares_data_third_parties: bool = True
    cross_border_processing: bool = False
    is_significant_data_fiduciary: bool = False
    operates_in_regulated_sector: bool = False
    has_grievance_mechanism: bool = True
    has_dpo_or_officer: bool = False


class ControlApplicability(BaseModel):
    control_id: str
    is_applicable: bool
    status_override: Optional[AssessmentStatus] = None
    reason: str = ""


class ApplicabilityEngine:
    """Evaluates applicability of regulatory controls to the specific organisation context."""

    @staticmethod
    def evaluate_applicability(
        controls: List[ControlDefinition],
        profile: Optional[OrganisationProfile] = None,
        assessment_date_str: Optional[str] = None,
    ) -> Dict[str, ControlApplicability]:
        effective_controls = {c.control_id: c for c in RegulatoryVersionService.get_effective_controls(assessment_date_str)}
        org_profile = profile or OrganisationProfile()
        applicability_map: Dict[str, ControlApplicability] = {}

        for control in controls:
            cid = control.control_id
            
            # Check 1: Regulatory Commencement / Effective Date
            if cid not in effective_controls:
                applicability_map[cid] = ControlApplicability(
                    control_id=cid,
                    is_applicable=False,
                    status_override=AssessmentStatus.NOT_APPLICABLE,
                    reason="Requirement not yet effective for the selected assessment date.",
                )
                continue

            # Check 2: Children's Data Control (Section 9)
            if control.category == ControlCategory.CHILDRENS_DATA:
                if not org_profile.processes_children_data and not org_profile.targets_children:
                    applicability_map[cid] = ControlApplicability(
                        control_id=cid,
                        is_applicable=False,
                        status_override=AssessmentStatus.NOT_APPLICABLE,
                        reason="Organisation profile declares no targeting or intentional collection of children's personal data.",
                    )
                    continue

            # Check 3: Significant Data Fiduciary Requirements (Section 10)
            if control.category == ControlCategory.SIGNIFICANT_DATA_FIDUCIARY:
                is_large_scale = org_profile.approx_data_principals in ("100k_to_1m", "over_1m")
                if not org_profile.is_significant_data_fiduciary and not (is_large_scale and org_profile.processes_high_impact_data):
                    applicability_map[cid] = ControlApplicability(
                        control_id=cid,
                        is_applicable=False,
                        status_override=AssessmentStatus.NOT_APPLICABLE,
                        reason="Organisation does not meet criteria for designation as a Significant Data Fiduciary.",
                    )
                    continue

            # Check 4: Processor / Third-Party Governance (Section 8(2))
            if control.category == ControlCategory.PROCESSOR_GOVERNANCE:
                if not org_profile.uses_third_party_processors and not org_profile.shares_data_third_parties:
                    applicability_map[cid] = ControlApplicability(
                        control_id=cid,
                        is_applicable=False,
                        status_override=AssessmentStatus.NOT_APPLICABLE,
                        reason="Organisation profile states no engagement of external processors or data sharing.",
                    )
                    continue

            # Default: Control is applicable
            applicability_map[cid] = ControlApplicability(
                control_id=cid,
                is_applicable=True,
                status_override=None,
                reason="Applicable statutory obligation under DPDP Act, 2023.",
            )

        return applicability_map
