"""Finding model definition with standard DPDP assessment status and auditability."""
import enum
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import String, Float, DateTime, Text, ForeignKey, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ComplianceCategory(str, enum.Enum):
    NOTICE_TRANSPARENCY = "notice_transparency"
    CONSENT = "consent"
    PURPOSE_LIMITATION = "purpose_limitation"
    DATA_MINIMISATION = "data_minimisation"
    RETENTION = "retention"
    DATA_PRINCIPAL_RIGHTS = "data_principal_rights"
    GRIEVANCE_REDRESSAL = "grievance_redressal"
    SECURITY_SAFEGUARDS = "security_safeguards"
    BREACH_READINESS = "breach_readiness"
    CHILDRENS_DATA = "childrens_data"
    PROCESSOR_GOVERNANCE = "processor_governance"
    SIGNIFICANT_DATA_FIDUCIARY = "significant_data_fiduciary"
    ORGANISATIONAL_GOVERNANCE = "organisational_governance"


class FindingStatus(str, enum.Enum):
    PASS = "pass"
    POTENTIAL_GAP = "potential_gap"
    REVIEW_REQUIRED = "review_required"
    UNABLE_TO_DETERMINE = "unable_to_determine"
    NOT_APPLICABLE = "not_applicable"
    NOT_ASSESSED = "not_assessed"


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    control_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=FindingStatus.POTENTIAL_GAP.value, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    severity: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, default="MEDIUM")
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    evidence_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, default="AUTOMATED_OBSERVATION")
    verification_method: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, default="AUTOMATED_ANALYSIS")
    requires_human_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    evidence_ids: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    scan: Mapped["Scan"] = relationship("Scan", back_populates="findings")
