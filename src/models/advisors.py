"""Advisor and compensation structure models.

Handles the complex compensation structures for:
- Intrua W2 Advisors: Base salary + quarterly true-up to 20% GDC
- Intrua 1099 Advisors: Legacy (73-93%) and new tiered (75/80/variable)
- LFG W2 Advisors: 30% production + 20% expense budget
- LFG 1099 Advisors: 75% minus allocated staff costs
- Corporate Leads: 50% payout, LASI owns clients
"""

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
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class AdvisorType(str, enum.Enum):
    """Advisor classification types."""

    W2 = "w2"
    CONTRACTOR_1099 = "1099"
    CORPORATE_LEAD = "corporate_lead"


class CompensationStructure(str, enum.Enum):
    """Specific compensation structure identifiers."""

    INTRUA_W2 = "intrua_w2"  # Base + quarterly true-up to 20% GDC
    INTRUA_1099_LEGACY = "intrua_1099_legacy"  # 73-93% variable
    INTRUA_1099_TIERED = "intrua_1099_tiered"  # 75/80/variable by GDC
    LFG_W2 = "lfg_w2"  # 30% production + 20% expense budget
    LFG_1099 = "lfg_1099"  # 75% minus staff costs
    LFG_CORPORATE_LEAD = "lfg_corporate_lead"  # 50% payout
    BD_STANDARD = "bd_standard"  # Broker-dealer standard


class Advisor(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """Master advisor record with classification and entity assignment."""

    __tablename__ = "advisors"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    sub_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sub_entities.id")
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    advisor_type: Mapped[AdvisorType] = mapped_column(Enum(AdvisorType), nullable=False)
    compensation_structure: Mapped[CompensationStructure] = mapped_column(
        Enum(CompensationStructure), nullable=False
    )
    crd_number: Mapped[str | None] = mapped_column(String(50))
    pandia_advisor_id: Mapped[str | None] = mapped_column(String(100))
    hire_date: Mapped[date | None] = mapped_column(Date)
    termination_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    entity: Mapped["Entity"] = relationship("Entity", back_populates="advisors")
    intrua_w2_comp: Mapped["IntuaW2Compensation | None"] = relationship(
        back_populates="advisor", uselist=False
    )
    intrua_1099_comp: Mapped["Intua1099Compensation | None"] = relationship(
        back_populates="advisor", uselist=False
    )
    lfg_w2_comp: Mapped["LFGW2Compensation | None"] = relationship(
        back_populates="advisor", uselist=False
    )
    lfg_1099_comp: Mapped["LFG1099Compensation | None"] = relationship(
        back_populates="advisor", uselist=False
    )
    corporate_lead_comp: Mapped["CorporateLeadCompensation | None"] = relationship(
        back_populates="advisor", uselist=False
    )
    staff_allocations: Mapped[list["StaffAllocation"]] = relationship(back_populates="advisor")
    revenue_records: Mapped[list] = relationship("RevenueRecord", back_populates="advisor")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    __table_args__ = (
        Index("ix_advisor_entity", "entity_id"),
        Index("ix_advisor_active", "is_active"),
    )


class IntuaW2Compensation(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Intrua W2 advisor compensation tracking.
    Structure: Base salary + quarterly true-up to 20% of GDC (if hitting growth targets).
    No additional expenses deducted - 20% goes directly to advisor.
    """

    __tablename__ = "intrua_w2_compensation"

    advisor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id"), unique=True, nullable=False
    )
    base_salary: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    target_gdc_growth_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, comment="Annual growth target percentage"
    )
    payout_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.20"), comment="20% of GDC"
    )
    prior_year_gdc: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    current_year_target_gdc: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)

    advisor: Mapped[Advisor] = relationship(back_populates="intrua_w2_comp")


class Intua1099Compensation(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Intrua 1099 advisor compensation tracking.
    Legacy: 73-93% variable splits.
    New tiered: <$1M = 75%, $1M-$2M = 80%, >$2M = variable (manual).
    """

    __tablename__ = "intrua_1099_compensation"

    advisor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id"), unique=True, nullable=False
    )
    is_legacy: Mapped[bool] = mapped_column(Boolean, default=False)
    legacy_payout_rate: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4), comment="Legacy negotiated rate (0.73-0.93)"
    )
    # Tiered structure (new advisors)
    tier_1_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.75"), comment="GDC < $1M"
    )
    tier_2_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.80"), comment="GDC $1M-$2M"
    )
    tier_3_rate: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4), comment="GDC > $2M (manual input)"
    )
    tier_1_threshold: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("1000000")
    )
    tier_2_threshold: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("2000000")
    )
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    migration_flag: Mapped[bool] = mapped_column(
        Boolean, default=False, comment="Flag for migration from legacy to new structure"
    )

    advisor: Mapped[Advisor] = relationship(back_populates="intrua_1099_comp")


class LFGW2Compensation(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    LFG W2 advisor compensation tracking.
    Structure: 30% production payout + 20% expense budget.
    Expense budget is conditional on hitting budget targets.
    If below budget: trigger payout/expense reduction.
    """

    __tablename__ = "lfg_w2_compensation"

    advisor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id"), unique=True, nullable=False
    )
    production_payout_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.30"), comment="30% of production"
    )
    expense_budget_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.20"), comment="20% expense budget"
    )
    annual_production_budget: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Target production for the year"
    )
    annual_expense_budget: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), comment="Calculated as production_budget * expense_budget_rate"
    )
    payout_cut_trigger_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.90"),
        comment="Percentage of budget below which payout cut triggers",
    )
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)

    advisor: Mapped[Advisor] = relationship(back_populates="lfg_w2_comp")


class LFG1099Compensation(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    LFG 1099 advisor compensation tracking.
    Structure: 75% payout, but advisor covers ALL expenses including
    company-employed support staff (financial planners, CSAs, etc.).
    Net payout = (GDC * 75%) - all allocated staff costs.
    """

    __tablename__ = "lfg_1099_compensation"

    advisor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id"), unique=True, nullable=False
    )
    gross_payout_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.75"), comment="75% gross payout"
    )
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)

    advisor: Mapped[Advisor] = relationship(back_populates="lfg_1099_comp")


class CorporateLeadCompensation(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Corporate Leads (Schwab Advisor Network) compensation tracking.
    Structure: 50% payout to 1099 advisor, LASI owns the clients.
    Higher profitability due to lower payout rate vs standard 75%.
    """

    __tablename__ = "corporate_lead_compensation"

    advisor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id"), unique=True, nullable=False
    )
    payout_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.50"), comment="50% payout rate"
    )
    client_ownership: Mapped[str] = mapped_column(
        String(50), default="lasi", comment="LASI owns these clients"
    )
    schwab_network_id: Mapped[str | None] = mapped_column(String(100))
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)

    advisor: Mapped[Advisor] = relationship(back_populates="corporate_lead_comp")


class StaffAllocation(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Tracks company employees allocated to 1099 advisors (LFG).
    These costs are charged back against the advisor's 75% payout.
    """

    __tablename__ = "staff_allocations"

    advisor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id"), nullable=False
    )
    staff_name: Mapped[str] = mapped_column(String(200), nullable=False)
    staff_role: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="e.g., financial_planner, csa, support"
    )
    annual_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    allocation_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("1.0"),
        comment="Percentage of staff cost allocated to this advisor",
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    advisor: Mapped[Advisor] = relationship(back_populates="staff_allocations")

    @property
    def allocated_cost(self) -> Decimal:
        return self.annual_cost * self.allocation_pct

    __table_args__ = (
        Index("ix_staff_alloc_advisor", "advisor_id", "is_active"),
    )
