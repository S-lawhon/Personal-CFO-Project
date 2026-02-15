"""Intercompany transaction and LNS charge models."""

import enum
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Enum, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class IntercompanyType(str, enum.Enum):
    """Types of intercompany transactions."""

    LNS_CHARGE = "lns_charge"  # Larson Network Services
    LCM_FEE = "lcm_fee"  # Larson Capital Management
    INVESTMENT_ALLOCATION = "investment_allocation"  # Investments Division
    OTHER = "other"


class IntercompanyTransaction(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Tracks all intercompany transactions between LASI entities
    and related LFH entities.
    """

    __tablename__ = "intercompany_transactions"

    from_entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    to_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id")
    )
    transaction_type: Mapped[IntercompanyType] = mapped_column(
        Enum(IntercompanyType), nullable=False
    )
    period: Mapped[str] = mapped_column(String(7), nullable=False, comment="YYYY-MM")
    posting_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    netsuite_reference: Mapped[str | None] = mapped_column(String(200))
    is_reconciled: Mapped[bool] = mapped_column(default=False)

    __table_args__ = (
        Index("ix_ic_period", "period"),
        Index("ix_ic_type", "transaction_type", "period"),
    )


class LNSCharge(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Larson Network Services charges to LASI entities.
    Current year: 4.5% of gross revenue (fixed for this year).
    Rate adjusted annually based on projected LNS operating costs.
    """

    __tablename__ = "lns_charges"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    fiscal_year: Mapped[int] = mapped_column(nullable=False)
    period: Mapped[str] = mapped_column(String(7), nullable=False, comment="YYYY-MM")
    charge_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), nullable=False, comment="e.g., 0.045 for 4.5%"
    )
    gross_revenue_basis: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, comment="Gross revenue used as basis for charge"
    )
    charge_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, comment="gross_revenue_basis * charge_rate"
    )
    is_actual: Mapped[bool] = mapped_column(
        default=True, comment="True for actual, False for estimated/forecast"
    )
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        Index("ix_lns_entity_period", "entity_id", "period"),
        Index("ix_lns_year", "fiscal_year"),
    )
