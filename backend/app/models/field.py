"""Form field model definition."""
import enum
from typing import Optional
from sqlalchemy import String, Boolean, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PiiCategory(str, enum.Enum):
    IDENTITY = "IDENTITY"
    CONTACT = "CONTACT"
    ADDRESS = "ADDRESS"
    DATE_OF_BIRTH = "DATE_OF_BIRTH"
    GOVERNMENT_ID = "GOVERNMENT_ID"
    FINANCIAL = "FINANCIAL"
    HEALTH = "HEALTH"
    AUTHENTICATION = "AUTHENTICATION"
    OTHER = "OTHER"
    UNKNOWN = "UNKNOWN"


class Field(Base):
    __tablename__ = "fields"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(64), default="text", nullable=False)
    label: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    placeholder: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pii_category: Mapped[PiiCategory] = mapped_column(
        Enum(PiiCategory), default=PiiCategory.UNKNOWN, nullable=False
    )

    # Relationship
    scan: Mapped["Scan"] = relationship("Scan", back_populates="fields")
