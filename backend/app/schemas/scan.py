"""Pydantic schemas for Scan lifecycle."""
from typing import Optional, Dict, Any
from urllib.parse import urlparse
from pydantic import BaseModel, Field, field_validator
from app.scanner.url_validator import URLSecurityValidator
from app.core.config import settings


class ScanCreateRequest(BaseModel):
    url: str = Field(..., description="Target website or form URL to scan")
    organisation_profile: Optional[Dict[str, Any]] = Field(default=None, description="Optional onboarding questionnaire responses")

    @field_validator("url")
    @classmethod
    def validate_target_url(cls, v: str) -> str:
        v = v.strip()
        is_safe, reason = URLSecurityValidator.is_safe_url(v, allow_local=settings.ALLOW_LOCAL_URLS)
        if not is_safe:
            raise ValueError(f"URL validation failed: {reason}")
        return v


class ScanCreateResponse(BaseModel):
    scan_id: str
    status: str = "queued"


class ScanStatusResponse(BaseModel):
    scan_id: str
    status: str
    current_step: str = ""
    step_index: int = 0
    progress: int = 0
    url: Optional[str] = None
    error: Optional[str] = None
    error_code: Optional[str] = None


class OrganisationProfileUpdateRequest(BaseModel):
    profile: Dict[str, Any] = Field(..., description="Updated organisation questionnaire responses")
