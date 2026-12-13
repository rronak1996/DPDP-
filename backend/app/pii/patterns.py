"""Pattern definitions for deterministic PII classification."""
import re
from app.models.field import PiiCategory

# Regex patterns mapped to PII Categories
PII_PATTERNS = {
    PiiCategory.CONTACT: re.compile(
        r"\b(e[-_]?mail|mail|phone|mobile|telephone|cell|contact[-_]?no|contact[-_]?number|fax)\b",
        re.I,
    ),
    PiiCategory.AUTHENTICATION: re.compile(
        r"\b(pass(word)?|pwd|secret|auth|token|otp|pin|passcode)\b",
        re.I,
    ),
    PiiCategory.GOVERNMENT_ID: re.compile(
        r"\b(aadhaar|aadhar|uidai|pan|ssn|social[-_]?security|national[-_]?id|passport|voter[-_]?id|driving[-_]?licen[sc]e)\b",
        re.I,
    ),
    PiiCategory.DATE_OF_BIRTH: re.compile(
        r"\b(dob|birth[-_]?date|date[-_]?of[-_]?birth|birthday|bday)\b",
        re.I,
    ),
    PiiCategory.FINANCIAL: re.compile(
        r"\b(salary|income|credit[-_]?card|debit[-_]?card|card[-_]?number|cvv|cvc|bank|account[-_]?no|iban|upi|tax[-_]?bracket)\b",
        re.I,
    ),
    PiiCategory.HEALTH: re.compile(
        r"\b(health|medical|diagnosis|blood[-_]?group|disability|prescription|patient|disease)\b",
        re.I,
    ),
    PiiCategory.ADDRESS: re.compile(
        r"\b(address|street|city|state|zip|postal[-_]?code|pincode|country|residence)\b",
        re.I,
    ),
    PiiCategory.IDENTITY: re.compile(
        r"\b(full[-_]?name|first[-_]?name|fname|last[-_]?name|lname|name|username|user[-_]?id|gender|nationality)\b",
        re.I,
    ),
}
