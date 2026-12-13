"""Field schema for API response."""
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.models.field import PiiCategory


class FieldResponse(BaseModel):
    id: str
    name: str
    type: str
    label: Optional[str] = None
    placeholder: Optional[str] = None
    required: bool = False
    pii_category: PiiCategory

    model_config = ConfigDict(from_attributes=True)
