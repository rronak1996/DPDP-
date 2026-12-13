"""Tests for the Retention Engine."""
import os
import pytest
from app.scanner.playwright_scanner import PlaywrightScanner
from app.evidence.extractor import extract_evidence
from app.pii.classifier import classify_fields
from app.compliance.retention import RetentionEngine
from app.models.finding import FindingStatus

SAMPLES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "samples"))


def read_sample(filename: str) -> str:
    path = os.path.join(SAMPLES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def test_retention_engine_compliant_form():
    """Form with '12 months' retention duration should pass retention checks."""
    html = read_sample("compliant-form.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/signup", html)
    evidence = extract_evidence(snapshot)
    fields = classify_fields(snapshot.forms[0].fields)

    engine = RetentionEngine()
    result = engine.evaluate(evidence, fields, snapshot)

    assert result.status == FindingStatus.PASS
    period_check = next(c for c in result.checks if c.check_id == "explicit_period_specified")
    assert period_check.status == FindingStatus.PASS
    assert "12 months" in period_check.description


def test_retention_engine_retention_gap_form():
    """Form with vague 'as long as necessary at our sole discretion' must be flagged."""
    html = read_sample("retention-gap.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/contact", html)
    evidence = extract_evidence(snapshot)
    fields = classify_fields(snapshot.forms[0].fields)

    engine = RetentionEngine()
    result = engine.evaluate(evidence, fields, snapshot)

    assert result.status == FindingStatus.POTENTIAL_GAP
    vague_check = next(c for c in result.checks if c.check_id == "non_vague_retention")
    assert vague_check.status == FindingStatus.POTENTIAL_GAP
