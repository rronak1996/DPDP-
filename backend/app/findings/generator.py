"""Converts compliance check evaluations into structured, explainable findings."""
import uuid
from typing import List
from app.compliance.base import EngineEvaluationResult
from app.models.finding import Finding, FindingStatus


def generate_findings(scan_id: str, evaluation_results: List[EngineEvaluationResult]) -> List[Finding]:
    """Generates traceable findings from engine evaluation checks with full audit attributes."""
    findings: List[Finding] = []

    for eval_result in evaluation_results:
        cat_str = str(eval_result.category.value if hasattr(eval_result.category, "value") else eval_result.category)
        for check in eval_result.checks:
            finding_id = f"find_{uuid.uuid4().hex[:8]}"
            status_val = str(check.status.value if hasattr(check.status, "value") else check.status)
            findings.append(
                Finding(
                    id=finding_id,
                    scan_id=scan_id,
                    control_id=check.control_id or "",
                    category=cat_str,
                    status=status_val,
                    title=check.title,
                    description=check.description,
                    recommendation=check.recommendation,
                    impact=check.impact or "",
                    severity=check.severity or "HIGH",
                    confidence=check.confidence,
                    evidence_type=check.evidence_type or "AUTOMATED_OBSERVATION",
                    verification_method=check.verification_method or "AUTOMATED_ANALYSIS",
                    requires_human_review=check.requires_human_review,
                    evidence_ids=check.evidence_ids or [],
                )
            )

    return findings
