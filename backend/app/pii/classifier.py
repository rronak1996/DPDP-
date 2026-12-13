"""Multi-signal deterministic PII field classifier."""
import re
from typing import List
from app.scanner.models import FieldSnapshot
from app.models.field import PiiCategory
from app.pii.models import ClassifiedField
from app.pii.patterns import PII_PATTERNS


def classify_field(snapshot: FieldSnapshot) -> ClassifiedField:
    """Classifies a single form field using name, type, label, placeholder, and nearby text signals."""
    # 0. Checkbox check (Consent controls or agreements should not be classified as PII data inputs)
    if snapshot.is_checkbox:
        return ClassifiedField(
            name=snapshot.name,
            type=snapshot.type,
            label=snapshot.label,
            placeholder=snapshot.placeholder,
            required=snapshot.required,
            pii_category=PiiCategory.OTHER,
            confidence=1.0,
        )

    # 1. Immediate HTML5 type check
    if snapshot.type == "email":
        return ClassifiedField(
            name=snapshot.name,
            type=snapshot.type,
            label=snapshot.label,
            placeholder=snapshot.placeholder,
            required=snapshot.required,
            pii_category=PiiCategory.CONTACT,
            confidence=0.98,
        )
    if snapshot.type == "password":
        return ClassifiedField(
            name=snapshot.name,
            type=snapshot.type,
            label=snapshot.label,
            placeholder=snapshot.placeholder,
            required=snapshot.required,
            pii_category=PiiCategory.AUTHENTICATION,
            confidence=0.99,
        )
    if snapshot.type == "tel":
        return ClassifiedField(
            name=snapshot.name,
            type=snapshot.type,
            label=snapshot.label,
            placeholder=snapshot.placeholder,
            required=snapshot.required,
            pii_category=PiiCategory.CONTACT,
            confidence=0.98,
        )

    # 2. Multi-signal textual combination with normalized punctuation
    signals = [
        snapshot.name or "",
        snapshot.label or "",
        snapshot.placeholder or "",
        snapshot.nearby_text or "",
    ]
    raw_signals = " ".join(signals).lower()
    # Replace underscores and hyphens with spaces for clean word-boundary matching
    normalized_signals = re.sub(r"[_\-\.]", " ", raw_signals)

    # 3. Match against ordered PII patterns
    # Higher risk categories checked first to avoid broad matches
    priority_order = [
        PiiCategory.GOVERNMENT_ID,
        PiiCategory.FINANCIAL,
        PiiCategory.HEALTH,
        PiiCategory.AUTHENTICATION,
        PiiCategory.DATE_OF_BIRTH,
        PiiCategory.CONTACT,
        PiiCategory.ADDRESS,
        PiiCategory.IDENTITY,
    ]

    for category in priority_order:
        pattern = PII_PATTERNS[category]
        if pattern.search(raw_signals) or pattern.search(normalized_signals):
            return ClassifiedField(
                name=snapshot.name,
                type=snapshot.type,
                label=snapshot.label,
                placeholder=snapshot.placeholder,
                required=snapshot.required,
                pii_category=category,
                confidence=0.95,
            )

    return ClassifiedField(
        name=snapshot.name,
        type=snapshot.type,
        label=snapshot.label,
        placeholder=snapshot.placeholder,
        required=snapshot.required,
        pii_category=PiiCategory.UNKNOWN,
        confidence=0.50,
    )


def classify_fields(snapshots: List[FieldSnapshot]) -> List[ClassifiedField]:
    """Classifies a list of extracted field snapshots."""
    return [classify_field(f) for f in snapshots]
