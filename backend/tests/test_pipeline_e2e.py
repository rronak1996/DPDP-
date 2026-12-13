"""End-to-end integration tests for the full compliance pipeline."""
import os
import pytest
from app.scanner.playwright_scanner import PlaywrightScanner
from app.evidence.extractor import extract_evidence
from app.pii.classifier import classify_fields
from app.compliance.registry import ComplianceRegistry
from app.findings.generator import generate_findings
from app.scoring.calculator import ScoringCalculator
from app.models.finding import FindingStatus

SAMPLES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "samples"))


def read_sample(filename: str) -> str:
    path = os.path.join(SAMPLES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def test_full_pipeline_compliant_sample():
    """Validates end-to-end pipeline execution on compliant-form.html."""
    html = read_sample("compliant-form.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/signup", html)

    # 1. PII
    fields = []
    for f in snapshot.forms:
        fields.extend(f.fields)
    classified = classify_fields(fields)
    assert len(classified) == 4
    
    # 3 data entry fields + 1 checkbox (classified as OTHER)
    pii_types = {c.name: c.pii_category for c in classified}
    assert pii_types["full_name"].value == "IDENTITY"
    assert pii_types["email"].value == "CONTACT"
    assert pii_types["password"].value == "AUTHENTICATION"
    assert pii_types["consent"].value == "OTHER"

    # 2. Evidence
    evidence = extract_evidence(snapshot)
    assert len(evidence) >= 4

    # 3. Compliance Engines
    engines = ComplianceRegistry.get_active_engines()
    eval_results = [e.evaluate(evidence, classified, snapshot) for e in engines]
    assert len(eval_results) >= 3

    # 4. Findings
    findings = generate_findings("test_scan_123", eval_results)
    assert len(findings) > 0

    # 5. Scoring
    scores = ScoringCalculator.calculate(eval_results)
    assert scores.overall_score >= 80
    assert scores.consent_score >= 80
    assert scores.purpose_score >= 80
    assert scores.retention_score >= 80


def test_full_pipeline_gaps_detected():
    """Validates that gaps are surfaced on purpose-gap sample."""
    html = read_sample("purpose-gap.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/newsletter", html)

    fields = []
    for f in snapshot.forms:
        fields.extend(f.fields)
    classified = classify_fields(fields)

    evidence = extract_evidence(snapshot)
    engines = ComplianceRegistry.get_active_engines()
    eval_results = [e.evaluate(evidence, classified, snapshot) for e in engines]
    findings = generate_findings("test_scan_456", eval_results)

    # Must contain a finding for disproportionate fields
    gap_findings = [f for f in findings if f.status == FindingStatus.POTENTIAL_GAP]
    assert len(gap_findings) >= 1
    assert any("Disproportionate" in f.title for f in gap_findings)
