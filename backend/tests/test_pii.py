"""Tests for PII Field Classifier."""
import pytest
from app.scanner.models import FieldSnapshot
from app.models.field import PiiCategory
from app.pii.classifier import classify_field


def test_classify_contact_email():
    """Validates email classification across various cues."""
    f1 = FieldSnapshot(name="user_email", type="text", label="Work Email")
    assert classify_field(f1).pii_category == PiiCategory.CONTACT

    f2 = FieldSnapshot(name="e-mail", type="email")
    assert classify_field(f2).pii_category == PiiCategory.CONTACT


def test_classify_government_id():
    """Validates government ID classification (Aadhaar, SSN, PAN)."""
    f1 = FieldSnapshot(name="aadhaar_number", type="text", label="Enter Aadhaar Number")
    assert classify_field(f1).pii_category == PiiCategory.GOVERNMENT_ID

    f2 = FieldSnapshot(name="pan_card", type="text", placeholder="ABCDE1234F")
    assert classify_field(f2).pii_category == PiiCategory.GOVERNMENT_ID


def test_classify_authentication():
    """Validates authentication field classification."""
    f1 = FieldSnapshot(name="pwd", type="password")
    assert classify_field(f1).pii_category == PiiCategory.AUTHENTICATION


def test_classify_financial():
    """Validates financial field classification."""
    f1 = FieldSnapshot(name="annual_income", type="text", label="Annual Income (INR)")
    assert classify_field(f1).pii_category == PiiCategory.FINANCIAL


def test_classify_unknown():
    """Validates unknown/custom field classification."""
    f1 = FieldSnapshot(name="favorite_color", type="text", label="Favorite Color")
    assert classify_field(f1).pii_category == PiiCategory.UNKNOWN
