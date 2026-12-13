"""Tests for evidence extraction from PageSnapshots."""
import pytest
from app.scanner.models import PageSnapshot, ConsentControlSnapshot, LinkSnapshot
from app.models.evidence import EvidenceType
from app.evidence.extractor import extract_evidence


def test_extract_evidence_from_consent_control():
    snapshot = PageSnapshot(
        url="https://example.com/test",
        consent_controls=[
            ConsentControlSnapshot(
                control_type="checkbox",
                name="agree",
                is_checked=False,
                associated_text="I agree to terms and privacy policy",
                is_affirmative_opt_in=True,
            )
        ],
        links=[
            LinkSnapshot(
                text="Privacy Policy",
                href="/privacy",
                is_privacy_related=True,
            )
        ],
        page_text_snippets=[
            "We retain your data for 12 months following account closure."
        ],
    )

    ev_list = extract_evidence(snapshot)
    assert len(ev_list) == 3

    categories = [e.category for e in ev_list]
    assert "consent" in categories
    assert "retention" in categories

    retention_ev = next(e for e in ev_list if e.category == "retention")
    assert retention_ev.type == EvidenceType.RETENTION_TEXT
    assert "12 months" in retention_ev.original_text
