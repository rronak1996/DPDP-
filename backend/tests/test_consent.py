"""Tests for the Consent Compliance Engine."""
import os
import pytest
from app.scanner.playwright_scanner import PlaywrightScanner
from app.evidence.extractor import extract_evidence
from app.pii.classifier import classify_fields
from app.compliance.consent import ConsentEngine
from app.models.finding import FindingStatus

SAMPLES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "samples"))


def read_sample(filename: str) -> str:
    path = os.path.join(SAMPLES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def test_consent_engine_compliant_form():
    """Compliant form should score well and pass consent checks."""
    html = read_sample("compliant-form.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/signup", html)
    evidence = extract_evidence(snapshot)
    fields = classify_fields(snapshot.forms[0].fields)

    engine = ConsentEngine()
    result = engine.evaluate(evidence, fields, snapshot)

    assert result.score >= 80
    assert result.status == FindingStatus.PASS
    # Affirmative action check must pass (unticked checkbox)
    affirmative_check = next(c for c in result.checks if c.check_id == "affirmative_action")
    assert affirmative_check.status == FindingStatus.PASS


def test_consent_engine_consent_gap_form():
    """Consent gap form (pre-ticked checkbox) must be flagged with POTENTIAL_GAP."""
    html = read_sample("consent-gap.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/subscribe", html)
    evidence = extract_evidence(snapshot)
    fields = classify_fields(snapshot.forms[0].fields)

    engine = ConsentEngine()
    result = engine.evaluate(evidence, fields, snapshot)

    assert result.status == FindingStatus.POTENTIAL_GAP
    # Affirmative action must be flagged because checkbox is pre-checked
    affirmative_check = next(c for c in result.checks if c.check_id == "affirmative_action")
    assert affirmative_check.status == FindingStatus.POTENTIAL_GAP
