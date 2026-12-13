"""Deterministic DPDP Compliance Scoring Engine with Evidence Score, Coverage, and Qualitative Determination."""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.models.finding import FindingStatus, ComplianceCategory
from app.compliance.base import EngineEvaluationResult, CheckResult


class CalculatedScores(BaseModel):
    # Core DPDP Assessment Platform metrics
    evidence_score: int = Field(..., description="0-100 score reflecting positive evidence across evaluated controls")
    assessment_coverage: float = Field(..., description="Percentage of applicable controls evaluated with sufficient evidence")
    determination_status: str = Field(..., description="Qualitative status: SUBSTANTIALLY EVIDENCED, POTENTIAL GAPS DETECTED, REVIEW REQUIRED, INSUFFICIENT EVIDENCE")
    assessment_confidence: float = Field(default=0.85, description="Aggregate evidence confidence score (0.0 - 1.0)")
    
    # Granular control counts
    total_applicable_controls: int = 0
    evaluated_controls: int = 0
    passed_controls: int = 0
    gap_controls: int = 0
    review_required_controls: int = 0
    unable_controls: int = 0
    not_applicable_controls: int = 0

    # Category breakdowns
    category_scores: Dict[str, Dict[str, Any]] = Field(default_factory=dict)

    # Backward compatibility with legacy 3-pillar fields
    overall_score: int
    consent_score: int = 0
    consent_status: str = "unable_to_determine"
    purpose_score: int = 0
    purpose_status: str = "unable_to_determine"
    retention_score: int = 0
    retention_status: str = "unable_to_determine"


class ScoringCalculator:
    """Calculates evidence score, assessment coverage, and qualitative determination across DPDP controls."""

    @staticmethod
    def calculate(eval_results: List[EngineEvaluationResult]) -> CalculatedScores:
        all_checks: List[CheckResult] = []
        category_breakdowns: Dict[str, Dict[str, Any]] = {}

        for res in eval_results:
            cat_name = str(res.category.value if hasattr(res.category, "value") else res.category)
            all_checks.extend(res.checks)
            category_breakdowns[cat_name] = {
                "score": res.score,
                "status": str(res.status.value if hasattr(res.status, "value") else res.status),
                "checks_count": len(res.checks),
                "checks": [
                    {
                        "check_id": c.check_id,
                        "control_id": c.control_id,
                        "title": c.title,
                        "status": str(c.status.value if hasattr(c.status, "value") else c.status),
                        "severity": c.severity,
                        "confidence": c.confidence,
                        "evidence_type": c.evidence_type,
                    }
                    for c in res.checks
                ],
            }

        # Segregate checks by status
        applicable_checks: List[CheckResult] = []
        not_applicable_count = 0
        passed_count = 0
        gap_count = 0
        review_count = 0
        unable_count = 0

        for c in all_checks:
            c_status_str = str(c.status.value if hasattr(c.status, "value") else c.status).upper()
            if c_status_str == "NOT_APPLICABLE":
                not_applicable_count += 1
            else:
                applicable_checks.append(c)
                if c_status_str == "PASS":
                    passed_count += 1
                elif c_status_str == "POTENTIAL_GAP":
                    gap_count += 1
                elif c_status_str == "REVIEW_REQUIRED":
                    review_count += 1
                elif c_status_str in ("UNABLE_TO_DETERMINE", "NOT_ASSESSED"):
                    unable_count += 1

        total_applicable = len(applicable_checks)
        evaluated_checks = [
            c for c in applicable_checks
            if str(c.status.value if hasattr(c.status, "value") else c.status).upper() in ("PASS", "POTENTIAL_GAP", "REVIEW_REQUIRED")
        ]
        evaluated_count = len(evaluated_checks)

        # 1. Assessment Coverage (% of applicable controls with observable evidence)
        if total_applicable > 0:
            assessment_coverage = round((evaluated_count / total_applicable) * 100.0, 1)
        else:
            assessment_coverage = 100.0

        # 2. Evidence Score (0 - 100, where UNABLE_TO_DETERMINE does NOT penalize score)
        if evaluated_count > 0:
            total_points = sum(c.points_awarded for c in evaluated_checks)
            max_points = evaluated_count * 100
            evidence_score = max(0, min(100, round((total_points / max_points) * 100)))
        else:
            evidence_score = 0

        # 3. Assessment Confidence
        if evaluated_count > 0:
            avg_confidence = round(sum(c.confidence for c in evaluated_checks) / evaluated_count, 2)
        else:
            avg_confidence = 0.50

        # 4. Determination Status (Auditable qualitative status - NEVER "100% Compliant")
        if gap_count > 0:
            determination_status = "POTENTIAL GAPS DETECTED"
        elif review_count > 0:
            determination_status = "REVIEW REQUIRED"
        elif evaluated_count > 0 and evidence_score >= 80 and assessment_coverage >= 70.0:
            determination_status = "SUBSTANTIALLY EVIDENCED"
        else:
            determination_status = "INSUFFICIENT EVIDENCE"

        # Legacy 3-pillar fields for backward compatibility
        def get_cat_res(name_or_enum):
            target = str(name_or_enum.value if hasattr(name_or_enum, "value") else name_or_enum)
            for res in eval_results:
                r_name = str(res.category.value if hasattr(res.category, "value") else res.category)
                if r_name.lower() == target.lower():
                    return res
            return None

        consent_res = get_cat_res(ComplianceCategory.CONSENT)
        purpose_res = get_cat_res(ComplianceCategory.PURPOSE_LIMITATION)
        retention_res = get_cat_res(ComplianceCategory.RETENTION)

        c_score = consent_res.score if consent_res else 0
        p_score = purpose_res.score if purpose_res else 0
        r_score = retention_res.score if retention_res else 0

        c_status_str = (str(consent_res.status.value if hasattr(consent_res.status, "value") else consent_res.status) if consent_res else "unable_to_determine").lower()
        p_status_str = (str(purpose_res.status.value if hasattr(purpose_res.status, "value") else purpose_res.status) if purpose_res else "unable_to_determine").lower()
        r_status_str = (str(retention_res.status.value if hasattr(retention_res.status, "value") else retention_res.status) if retention_res else "unable_to_determine").lower()

        # Legacy 3-pillar overall score backward compatibility
        if c_score or p_score or r_score:
            legacy_overall = round((c_score + p_score + r_score) / 3.0)
            if evaluated_count == 0:
                evidence_score = legacy_overall
        else:
            legacy_overall = evidence_score

        return CalculatedScores(
            evidence_score=evidence_score,
            assessment_coverage=assessment_coverage,
            determination_status=determination_status,
            assessment_confidence=avg_confidence,
            total_applicable_controls=total_applicable,
            evaluated_controls=evaluated_count,
            passed_controls=passed_count,
            gap_controls=gap_count,
            review_required_controls=review_count,
            unable_controls=unable_count,
            not_applicable_controls=not_applicable_count,
            category_scores=category_breakdowns,
            overall_score=legacy_overall,
            consent_score=c_score,
            consent_status=c_status_str,
            purpose_score=p_score,
            purpose_status=p_status_str,
            retention_score=r_score,
            retention_status=r_status_str,
        )
