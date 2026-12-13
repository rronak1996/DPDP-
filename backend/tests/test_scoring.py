"""Tests for the deterministic scoring calculator."""
import pytest
from app.models.finding import FindingStatus, ComplianceCategory
from app.compliance.base import EngineEvaluationResult, CheckResult
from app.scoring.calculator import ScoringCalculator


def test_scoring_calculator_all_pass():
    """Validates overall score calculation when all three categories pass."""
    results = [
        EngineEvaluationResult(
            category=ComplianceCategory.CONSENT,
            status=FindingStatus.PASS,
            score=90,
            checks=[],
        ),
        EngineEvaluationResult(
            category=ComplianceCategory.PURPOSE_LIMITATION,
            status=FindingStatus.PASS,
            score=85,
            checks=[],
        ),
        EngineEvaluationResult(
            category=ComplianceCategory.RETENTION,
            status=FindingStatus.PASS,
            score=95,
            checks=[],
        ),
    ]

    scores = ScoringCalculator.calculate(results)
    assert scores.consent_score == 90
    assert scores.purpose_score == 85
    assert scores.retention_score == 95
    # (90 + 85 + 95) / 3 = 270 / 3 = 90
    assert scores.overall_score == 90
    assert scores.consent_status == "pass"


def test_scoring_calculator_potential_gaps():
    """Validates overall score calculation with potential gaps."""
    results = [
        EngineEvaluationResult(
            category=ComplianceCategory.CONSENT,
            status=FindingStatus.POTENTIAL_GAP,
            score=50,
            checks=[],
        ),
        EngineEvaluationResult(
            category=ComplianceCategory.PURPOSE_LIMITATION,
            status=FindingStatus.POTENTIAL_GAP,
            score=60,
            checks=[],
        ),
        EngineEvaluationResult(
            category=ComplianceCategory.RETENTION,
            status=FindingStatus.POTENTIAL_GAP,
            score=40,
            checks=[],
        ),
    ]

    scores = ScoringCalculator.calculate(results)
    # (50 + 60 + 40) / 3 = 150 / 3 = 50
    assert scores.overall_score == 50
    assert scores.consent_status == "potential_gap"
