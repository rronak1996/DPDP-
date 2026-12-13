"""PII classifier domain models."""
import uuid
from typing import Optional
from pydantic import BaseModel, Field
from app.models.field import PiiCategory


class ClassifiedField(BaseModel):
    id: str = Field(default_factory=lambda: f"fld_{uuid.uuid4().hex[:8]}")
    name: str
    type: str = "text"
    label: Optional[str] = None
    placeholder: Optional[str] = None
    required: bool = False
    pii_category: PiiCategory = PiiCategory.UNKNOWN
    confidence: float = 1.0
