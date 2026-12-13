"""Tests for the scanner HTML extractor and snapshot models."""
import os
import pytest
from app.scanner.playwright_scanner import PlaywrightScanner

SAMPLES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "samples"))


def read_sample(filename: str) -> str:
    path = os.path.join(SAMPLES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def test_extract_compliant_form():
    """Tests extraction from compliant-form.html."""
    html = read_sample("compliant-form.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/signup", html)

    assert snapshot.title == "Compliant Registration Form - Sample"
    assert len(snapshot.forms) == 1
    form = snapshot.forms[0]
    
    # Check fields
    field_names = [f.name for f in form.fields]
    assert "full_name" in field_names
    assert "email" in field_names
    assert "password" in field_names

    # Check consent control
    assert len(snapshot.consent_controls) >= 1
    consent_control = snapshot.consent_controls[0]
    assert consent_control.is_affirmative_opt_in is True  # Not pre-ticked
    assert consent_control.is_checked is False

    # Check privacy links
    privacy_links = [l for l in snapshot.links if l.is_privacy_related]
    assert len(privacy_links) >= 1
    assert "/privacy-policy" in privacy_links[0].href


def test_extract_consent_gap_form():
    """Tests extraction from consent-gap.html."""
    html = read_sample("consent-gap.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/subscribe", html)

    # In consent-gap, the checkbox is pre-checked (checked attribute)
    checked_controls = [c for c in snapshot.consent_controls if c.is_checked]
    assert len(checked_controls) >= 1
    assert checked_controls[0].is_affirmative_opt_in is False


def test_extract_purpose_gap_form():
    """Tests extraction from purpose-gap.html."""
    html = read_sample("purpose-gap.html")
    snapshot = PlaywrightScanner.scan_html("https://example.com/newsletter", html)

    form = snapshot.forms[0]
    field_names = [f.name for f in form.fields]
    assert "aadhaar_number" in field_names
    assert "income" in field_names
