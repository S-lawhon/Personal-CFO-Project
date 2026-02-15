"""Revenue tracking models including LCM revenue streams."""

import enum
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, Date, Enum, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class RevenueType(str, enum.Enum):
    """Revenue stream classifications."""

    RIA_ADVISORY_FEE = "ria_advisory_fee"
    BD_COMMISSION = "bd_commission"
    INVESTMENT_DIVISION_FEE = "investment_division_fee"
    LCM_FEE_REVENUE = "lcm_fee_revenue"  # Annual bonus (not through grid)
    LCM_CARRIED_INTEREST = "lcm_carried_interest"  # Through commission grid
    CORPORATE_LEAD_FEE = "corporate_lead_fee"  # Schwab Advisor Network
    OTHER = "other"


class LCMRevenueType(str, enum.Enum):
    """LCM-specific revenue classification."""

    FEE_REVENUE = "fee_revenue"  # Annual bonus payment
    CARRIED_INTEREST = "carried_interest"  # Through Pandia commission grid


class RevenueRecord(Base, UUIDMixin, TimestampMixin):
    """
    Detailed revenue records by entity, advisor, and type.
    Primary source of truth for revenue analytics.
    """

    __tablename__ = "revenue_records"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    sub_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sub_entities.id")
    )
    advisor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id")
    )
    revenue_type: Mapped[RevenueType] = mapped_column(Enum(RevenueType), nullable=False)
    period: Mapped[str] = mapped_column(String(7), nullable=False, comment="YYYY-MM")
    posting_date: Mapped[date] = mapped_column(Date, nullable=False)
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    net_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    gdc_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Gross Dealer Concession for advisor production"
    )
    source_system: Mapped[str] = mapped_column(String(50), default="netsuite")
    source_reference: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    is_organic: Mapped[bool] = mapped_column(Boolean, default=True)
    is_from_acquisition: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    entity: Mapped["Entity"] = relationship("Entity", back_populates="revenue_records")
    advisor: Mapped["Advisor | None"] = relationship("Advisor", back_populates="revenue_records")

    __table_args__ = (
        Index("ix_rev_entity_period", "entity_id", "period"),
        Index("ix_rev_advisor_period", "advisor_id", "period"),
        Index("ix_rev_type_period", "revenue_type", "period"),
        Index("ix_rev_sub_entity", "sub_entity_id", "period"),
    )


class LCMRevenue(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Specific tracking for LCM (Larson Capital Management) revenue.
    - Fee Revenue: Annual bonus payment (not through advisor grid)
    - Carried Interest: Through commission grid in Pandia (lumpy: $0 to 3-5% of LASI revenue)
    """

    __tablename__ = "lcm_revenue"

    fiscal_year: Mapped[int] = mapped_column(nullable=False)
    period: Mapped[str | None] = mapped_column(String(7), comment="YYYY-MM, null for annual")
    lcm_type: Mapped[LCMRevenueType] = mapped_column(Enum(LCMRevenueType), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    as_pct_of_lasi_revenue: Mapped[Decimal | None] = mapped_column(
        Numeric(7, 4), comment="This amount as percentage of total LASI revenue"
    )
    payment_date: Mapped[date | None] = mapped_column(Date)
    pandia_reference: Mapped[str | None] = mapped_column(
        String(200), comment="Reference for carried interest from Pandia"
    )
    notes: Mapped[str | None] = mapped_column(Text)
    is_forecast: Mapped[bool] = mapped_column(Boolean, default=False)
    scenario: Mapped[str | None] = mapped_column(
        String(50), comment="base, low, moderate, high for forecasts"
    )

    __table_args__ = (
        Index("ix_lcm_year_type", "fiscal_year", "lcm_type"),
    )
