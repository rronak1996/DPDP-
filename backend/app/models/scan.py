"""Scan / Assessment model definition."""
import enum
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import String, Integer, DateTime, Text, Enum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ScanStatus(str, enum.Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    status: Mapped[ScanStatus] = mapped_column(
        Enum(ScanStatus), default=ScanStatus.QUEUED, nullable=False
    )
    current_step: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    step_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Core Assessment Metrics (New Platform Model)
    evidence_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    assessment_coverage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    determination_status: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    assessment_confidence: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, default="MEDIUM")

    # Scope & Organisation Metadata
    organisation_profile: Mapped[Optional[dict]] = mapped_column(JSON, default=dict, nullable=True)
    scope_metadata: Mapped[Optional[dict]] = mapped_column(JSON, default=dict, nullable=True)
    control_results: Mapped[Optional[dict]] = mapped_column(JSON, default=dict, nullable=True)

    # Legacy Backward Compatibility fields
    overall_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    consent_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    consent_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    purpose_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    purpose_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    retention_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    retention_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    # Errors
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    fields: Mapped[List["Field"]] = relationship(
        "Field", back_populates="scan", cascade="all, delete-orphan", lazy="selectin"
    )
    evidence: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="scan", cascade="all, delete-orphan", lazy="selectin"
    )
    findings: Mapped[List["Finding"]] = relationship(
        "Finding", back_populates="scan", cascade="all, delete-orphan", lazy="selectin"
    )
