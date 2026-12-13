"""Comprehensive Scan Result schemas supporting Evidence Score, Coverage, Scope, and Organisation Profile."""
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from app.schemas.field import FieldResponse
from app.schemas.evidence import EvidenceResponse
from app.schemas.finding import FindingResponse


class CategoryScoreDetail(BaseModel):
    score: int
    status: str


class ScanErrorDetail(BaseModel):
    code: str
    message: str


class ScanResultResponse(BaseModel):
    scan_id: str
    url: str
    status: str

    # Core Assessment Platform metrics
    evidence_score: Optional[int] = Field(default=None, description="0-100 score reflecting positive evidence across evaluated controls")
    assessment_coverage: Optional[float] = Field(default=None, description="Percentage of applicable controls evaluated")
    determination_status: Optional[str] = Field(default=None, description="Qualitative status: SUBSTANTIALLY EVIDENCED, POTENTIAL GAPS DETECTED, etc.")
    assessment_confidence: Optional[float] = Field(default=None, description="0.0 - 1.0 confidence score")

    # Scope and Organisation context
    scope_metadata: Optional[Dict[str, Any]] = Field(default=None, description="Subdomain discovery and crawl boundary scope")
    organisation_profile: Optional[Dict[str, Any]] = Field(default=None, description="Questionnaire responses affecting control applicability")
    control_results: Optional[Dict[str, Any]] = Field(default=None, description="Evaluated control items by category")

    # Legacy fields for backward compatibility
    overall_score: Optional[int] = None
    categories: Optional[Dict[str, CategoryScoreDetail]] = None

    # Granular artifacts
    findings: List[FindingResponse] = []
    fields_detected: List[FieldResponse] = []
    evidence: List[EvidenceResponse] = []
    error: Optional[ScanErrorDetail] = None
