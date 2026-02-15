"""Historical data normalization models for 5-year data migration."""

import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class ChangeType(str, enum.Enum):
    """Types of structural changes that require normalization."""

    ENTITY_FORMATION = "entity_formation"
    ENTITY_MERGER = "entity_merger"
    ENTITY_SPLIT = "entity_split"
    ACCOUNT_REMAP = "account_remap"
    COMP_STRUCTURE_CHANGE = "comp_structure_change"
    CLASSIFICATION_CHANGE = "classification_change"
    OTHER = "other"


class NormalizationRule(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Defines a normalization rule for mapping historical data to current structure.
    Each rule captures one structural change and how to transform the data.
    """

    __tablename__ = "normalization_rules"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    change_type: Mapped[ChangeType] = mapped_column(Enum(ChangeType), nullable=False)
    effective_date: Mapped[date] = mapped_column(
        Date, nullable=False, comment="Date the structural change occurred"
    )
    applies_to_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id")
    )
    # Transformation configuration
    source_config: Mapped[dict | None] = mapped_column(
        JSON, comment="Source structure details (old entity/account mapping)"
    )
    target_config: Mapped[dict | None] = mapped_column(
        JSON, comment="Target structure details (current entity/account mapping)"
    )
    transformation_logic: Mapped[str | None] = mapped_column(
        Text, comment="SQL or Python logic for the transformation"
    )
    assumptions: Mapped[str | None] = mapped_column(
        Text, comment="Documentation of assumptions made during normalization"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_validated: Mapped[bool] = mapped_column(Boolean, default=False)
    validated_by: Mapped[str | None] = mapped_column(String(200))
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    logs: Mapped[list["NormalizationLog"]] = relationship(
        back_populates="rule", cascade="all, delete-orphan"
    )


class NormalizationLog(Base, UUIDMixin, TimestampMixin):
    """Audit log for normalization operations."""

    __tablename__ = "normalization_logs"

    rule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("normalization_rules.id"), nullable=False
    )
    operation: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="import, transform, validate, rollback"
    )
    period_start: Mapped[str] = mapped_column(String(7), nullable=False)
    period_end: Mapped[str] = mapped_column(String(7), nullable=False)
    records_processed: Mapped[int | None] = mapped_column()
    records_transformed: Mapped[int | None] = mapped_column()
    records_failed: Mapped[int | None] = mapped_column()
    status: Mapped[str] = mapped_column(String(50), default="pending")
    error_details: Mapped[str | None] = mapped_column(Text)
    validation_results: Mapped[dict | None] = mapped_column(JSON)

    rule: Mapped[NormalizationRule] = relationship(back_populates="logs")

    __table_args__ = (
        Index("ix_norm_log_rule_status", "rule_id", "status"),
    )


class HistoricalMapping(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Maps old entity/account structures to current ones for pro forma views.
    Enables toggling between 'as reported' and 'pro forma' historical views.
    """

    __tablename__ = "historical_mappings"

    mapping_type: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="entity, account, advisor, revenue_type"
    )
    source_identifier: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Old entity/account ID or name"
    )
    target_identifier: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Current entity/account ID or name"
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    allocation_pct: Mapped[float | None] = mapped_column(
        comment="For splits: percentage allocated to this target"
    )
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        Index("ix_hm_type_source", "mapping_type", "source_identifier"),
    )
