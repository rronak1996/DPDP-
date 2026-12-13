"""Evidence model definition supporting auditability, provenance, and classification."""
import enum
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Float, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EvidenceType(str, enum.Enum):
    FORM_FIELD = "FORM_FIELD"
    FORM_LABEL = "FORM_LABEL"
    PAGE_TEXT = "PAGE_TEXT"
    CONSENT_TEXT = "CONSENT_TEXT"
    PRIVACY_POLICY = "PRIVACY_POLICY"
    TERMS_LINK = "TERMS_LINK"
    PURPOSE_TEXT = "PURPOSE_TEXT"
    RETENTION_TEXT = "RETENTION_TEXT"
    RIGHTS_TEXT = "RIGHTS_TEXT"
    GRIEVANCE_TEXT = "GRIEVANCE_TEXT"
    SECURITY_TEXT = "SECURITY_TEXT"
    ORGANISATION_INPUT = "ORGANISATION_INPUT"


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    control_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, default="AUTOMATED_OBSERVATION")
    source: Mapped[str] = mapped_column(String(2048), nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    page_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    source_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, default="PRIMARY_DOMAIN")
    text: Mapped[str] = mapped_column(Text, nullable=False)
    dom_selector: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    extraction_method: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, default="DOM_TEXT")
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    scan: Mapped["Scan"] = relationship("Scan", back_populates="evidence")
