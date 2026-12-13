"""Data models representing raw observations extracted from scanned pages."""
from typing import List, Optional
from pydantic import BaseModel, Field


class FieldSnapshot(BaseModel):
    name: str = ""
    type: str = "text"
    label: Optional[str] = None
    placeholder: Optional[str] = None
    required: bool = False
    is_checkbox: bool = False
    is_checked: bool = False
    nearby_text: Optional[str] = None


class FormSnapshot(BaseModel):
    form_id: Optional[str] = None
    action: Optional[str] = None
    method: str = "POST"
    fields: List[FieldSnapshot] = Field(default_factory=list)


class LinkSnapshot(BaseModel):
    text: str = ""
    href: str = ""
    aria_label: Optional[str] = None
    is_privacy_related: bool = False


class ConsentControlSnapshot(BaseModel):
    control_type: str  # checkbox, radio, button
    name: Optional[str] = None
    is_checked: bool = False
    associated_text: str = ""
    is_affirmative_opt_in: bool = True


class PageSnapshot(BaseModel):
    url: str
    title: str = ""
    visible_text: str = ""
    forms: List[FormSnapshot] = Field(default_factory=list)
    links: List[LinkSnapshot] = Field(default_factory=list)
    consent_controls: List[ConsentControlSnapshot] = Field(default_factory=list)
    page_text_snippets: List[str] = Field(default_factory=list)
    linked_privacy_texts: List[str] = Field(default_factory=list)

    def get_all_visible_text(self) -> str:
        """Returns visible text combined with any text extracted from linked privacy policies."""
        parts = [self.visible_text]
        if self.linked_privacy_texts:
            parts.extend(self.linked_privacy_texts)
        return " ".join(parts).strip()
