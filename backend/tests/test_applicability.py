"""Tests for OrganisationProfile and ApplicabilityEngine."""
import pytest
from app.compliance.controls import REGULATORY_CONTROLS, AssessmentStatus
from app.compliance.applicability import OrganisationProfile, ApplicabilityEngine


def test_applicability_engine_default_profile():
    profile = OrganisationProfile()
    applicability = ApplicabilityEngine.evaluate_applicability(REGULATORY_CONTROLS, profile)

    # General controls should be applicable
    assert applicability["DPDP-NOTC-001"].is_applicable is True
    assert applicability["DPDP-CONS-001"].is_applicable is True
    assert applicability["DPDP-PURP-001"].is_applicable is True

    # Children's data control is NOT applicable by default
    assert applicability["DPDP-CHLD-001"].is_applicable is False
    assert applicability["DPDP-CHLD-001"].status_override == AssessmentStatus.NOT_APPLICABLE

    # Significant Data Fiduciary control is NOT applicable by default
    assert applicability["DPDP-SDF-001"].is_applicable is False
    assert applicability["DPDP-SDF-001"].status_override == AssessmentStatus.NOT_APPLICABLE


def test_applicability_engine_children_and_sdf_enabled():
    profile = OrganisationProfile(
        processes_children_data=True,
        targets_children=True,
        is_significant_data_fiduciary=True,
    )
    applicability = ApplicabilityEngine.evaluate_applicability(REGULATORY_CONTROLS, profile)

    assert applicability["DPDP-CHLD-001"].is_applicable is True
    assert applicability["DPDP-SDF-001"].is_applicable is True
