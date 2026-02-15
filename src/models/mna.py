"""M&A deal pipeline and acquisition tracking models."""

import enum
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class DealStage(str, enum.Enum):
    """M&A deal pipeline stages."""

    IDENTIFIED = "identified"
    INITIAL_OUTREACH = "initial_outreach"
    NDA_SIGNED = "nda_signed"
    PRELIMINARY_REVIEW = "preliminary_review"
    LOI_SUBMITTED = "loi_submitted"
    LOI_ACCEPTED = "loi_accepted"
    DUE_DILIGENCE = "due_diligence"
    DEFINITIVE_AGREEMENT = "definitive_agreement"
    REGULATORY_APPROVAL = "regulatory_approval"
    CLOSING = "closing"
    CLOSED = "closed"
    INTEGRATION = "integration"
    DEAD = "dead"


class ValuationMethodology(str, enum.Enum):
    """Valuation approaches for RIA acquisitions."""

    REVENUE_MULTIPLE = "revenue_multiple"
    EBITDA_MULTIPLE = "ebitda_multiple"
    BOOK_OF_BUSINESS = "book_of_business"
    DCF = "discounted_cash_flow"
    COMPARABLE_TRANSACTIONS = "comparable_transactions"


class MnaDeal(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """M&A deal pipeline tracking for RIA acquisitions."""

    __tablename__ = "mna_deals"

    target_name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_entity_type: Mapped[str] = mapped_column(
        String(50), default="ria", comment="Type of target (ria, bd, etc.)"
    )
    acquiring_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"),
        comment="Which LASI entity is acquiring (Intrua or LFG)",
    )
    stage: Mapped[DealStage] = mapped_column(
        Enum(DealStage), default=DealStage.IDENTIFIED
    )
    target_aum: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    target_revenue: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    target_ebitda: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    target_advisor_count: Mapped[int | None] = mapped_column(Integer)
    target_client_count: Mapped[int | None] = mapped_column(Integer)

    # Deal terms
    proposed_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    final_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    earnout_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    earnout_terms: Mapped[str | None] = mapped_column(Text)
    closing_date: Mapped[date | None] = mapped_column(Date)
    expected_close_date: Mapped[date | None] = mapped_column(Date)

    # Integration planning
    integration_to_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"),
        comment="Target entity/sub-entity after integration",
    )
    advisor_comp_structure_target: Mapped[str | None] = mapped_column(
        String(100), comment="Target compensation structure post-acquisition"
    )
    lns_charge_impact: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Estimated LNS charge on acquired revenue"
    )
    synergy_estimate: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))

    # Due diligence
    dd_checklist: Mapped[dict | None] = mapped_column(JSON)
    regulatory_notes: Mapped[str | None] = mapped_column(Text)
    risk_assessment: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    valuations: Mapped[list["ValuationModel"]] = relationship(
        back_populates="deal", cascade="all, delete-orphan"
    )
    earnout_schedule: Mapped[list["EarnoutSchedule"]] = relationship(
        back_populates="deal", cascade="all, delete-orphan"
    )
    integration_metrics: Mapped[list["IntegrationMetric"]] = relationship(
        back_populates="deal", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_deal_stage", "stage"),
    )


class ValuationModel(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """Valuation models for acquisition targets."""

    __tablename__ = "valuation_models"

    deal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("mna_deals.id"), nullable=False
    )
    methodology: Mapped[ValuationMethodology] = mapped_column(
        Enum(ValuationMethodology), nullable=False
    )
    multiple: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    basis_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Revenue or EBITDA used as basis"
    )
    implied_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    # Adjustments
    advisor_retention_adj: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Risk adjustment for advisor retention"
    )
    client_retention_adj: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Risk adjustment for client retention"
    )
    synergy_adj: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Value of synergies (LNS, platform)"
    )
    adjusted_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    assumptions: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    deal: Mapped[MnaDeal] = relationship(back_populates="valuations")


class EarnoutSchedule(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """Earnout payment tracking for acquisitions."""

    __tablename__ = "earnout_schedules"

    deal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("mna_deals.id"), nullable=False
    )
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    condition: Mapped[str | None] = mapped_column(
        Text, comment="Conditions for earnout payment"
    )
    is_paid: Mapped[bool] = mapped_column(Boolean, default=False)
    actual_payment_date: Mapped[date | None] = mapped_column(Date)
    actual_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    notes: Mapped[str | None] = mapped_column(Text)

    deal: Mapped[MnaDeal] = relationship(back_populates="earnout_schedule")


class IntegrationMetric(Base, UUIDMixin, TimestampMixin):
    """Post-acquisition integration tracking metrics."""

    __tablename__ = "integration_metrics"

    deal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("mna_deals.id"), nullable=False
    )
    metric_date: Mapped[date] = mapped_column(Date, nullable=False)
    metric_name: Mapped[str] = mapped_column(String(200), nullable=False)
    metric_category: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="advisor_retention, client_retention, revenue_synergy, cost_synergy, cultural",
    )
    target_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    actual_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    variance: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    notes: Mapped[str | None] = mapped_column(Text)

    deal: Mapped[MnaDeal] = relationship(back_populates="integration_metrics")

    __table_args__ = (
        Index("ix_integration_deal_date", "deal_id", "metric_date"),
    )
