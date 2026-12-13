"""Tests for the Purpose Limitation Engine."""
import os
import pytest
from app.scanner.playwright_scanner import PlaywrightScanner
from app.evidence.extractor import extract_evidence
from app.pii.classifier import classify_fields
from app.compliance.purpose import PurposeEngine
from app.models.finding import FindingStatus

SAMPLES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "samples"))


def read_sample(filename: str) -> str:
    path = os.path.join(SAMPLES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def test_purpose_engine_compliant_form():
    """Standard account registration should pass purpose checks."""
    html = read_sample("compliant-form.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/signup", html)
    evidence = extract_evidence(snapshot)
    fields = classify_fields(snapshot.forms[0].fields)

    engine = PurposeEngine()
    result = engine.evaluate(evidence, fields, snapshot)

    assert result.status == FindingStatus.PASS
    assert result.score >= 80


def test_purpose_engine_purpose_gap_form():
    """Newsletter requesting Aadhaar and annual income must flag disproportionate fields."""
    html = read_sample("purpose-gap.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/newsletter", html)
    evidence = extract_evidence(snapshot)
    fields = classify_fields(snapshot.forms[0].fields)

    engine = PurposeEngine()
    result = engine.evaluate(evidence, fields, snapshot)

    assert result.status == FindingStatus.POTENTIAL_GAP
    # Proportionality check must be flagged
    necessity_check = next(c for c in result.checks if c.check_id == "field_necessity_alignment")
    assert necessity_check.status == FindingStatus.POTENTIAL_GAP
    assert "Disproportionate" in necessity_check.title
