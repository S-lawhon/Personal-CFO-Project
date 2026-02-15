"""Budget and forecasting models."""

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


class BudgetStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    ACTIVE = "active"
    CLOSED = "closed"


class ForecastScenario(str, enum.Enum):
    """Forecast scenario types."""

    BASE = "base"
    OPTIMISTIC = "optimistic"
    PESSIMISTIC = "pessimistic"
    LCM_NO_CARRY = "lcm_no_carry"  # No carried interest
    LCM_LOW_CARRY = "lcm_low_carry"  # 1-2% carried interest
    LCM_HIGH_CARRY = "lcm_high_carry"  # 3-5% carried interest
    MARKET_DOWN_10 = "market_down_10"
    MARKET_DOWN_20 = "market_down_20"
    MARKET_DOWN_30 = "market_down_30"
    CUSTOM = "custom"


class Budget(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Annual budget by entity with approval workflow.
    Supports entity and sub-entity level budgeting.
    """

    __tablename__ = "budgets"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    sub_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sub_entities.id")
    )
    fiscal_year: Mapped[int] = mapped_column(nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[BudgetStatus] = mapped_column(
        Enum(BudgetStatus), default=BudgetStatus.DRAFT
    )
    total_revenue: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    total_expenses: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    total_compensation: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    lns_charge_estimate: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    net_income: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    approved_by: Mapped[str | None] = mapped_column(String(200))
    approved_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    line_items: Mapped[list["BudgetLineItem"]] = relationship(
        back_populates="budget", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_budget_entity_year", "entity_id", "fiscal_year"),
    )


class BudgetLineItem(Base, UUIDMixin, TimestampMixin):
    """Monthly budget line items with actuals comparison."""

    __tablename__ = "budget_line_items"

    budget_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("budgets.id"), nullable=False
    )
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chart_of_accounts.id")
    )
    advisor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id")
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    period: Mapped[str] = mapped_column(String(7), nullable=False, comment="YYYY-MM")
    budget_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    actual_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    variance: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    variance_pct: Mapped[Decimal | None] = mapped_column(Numeric(7, 4))

    budget: Mapped[Budget] = relationship(back_populates="line_items")

    __table_args__ = (
        Index("ix_bli_budget_period", "budget_id", "period"),
        Index("ix_bli_category", "category", "period"),
    )


class Forecast(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Rolling forecasts with scenario support.
    Triggered reforecasts on material events (LCM carry, acquisitions, etc.).
    """

    __tablename__ = "forecasts"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    scenario: Mapped[ForecastScenario] = mapped_column(
        Enum(ForecastScenario), default=ForecastScenario.BASE
    )
    start_period: Mapped[str] = mapped_column(String(7), nullable=False)
    end_period: Mapped[str] = mapped_column(String(7), nullable=False)
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    trigger_event: Mapped[str | None] = mapped_column(
        String(200), comment="Event that triggered this forecast (e.g., LCM carry receipt)"
    )

    # Assumptions stored as JSON-compatible text
    revenue_growth_assumption: Mapped[Decimal | None] = mapped_column(Numeric(7, 4))
    market_return_assumption: Mapped[Decimal | None] = mapped_column(Numeric(7, 4))
    lns_rate_assumption: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    lcm_carry_assumption: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    notes: Mapped[str | None] = mapped_column(Text)

    # Forecast values by period
    forecast_items: Mapped[list["ForecastLineItem"]] = relationship(
        back_populates="forecast", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_forecast_entity_scenario", "entity_id", "scenario"),
    )


class ForecastLineItem(Base, UUIDMixin, TimestampMixin):
    """Individual forecast line items by period."""

    __tablename__ = "forecast_line_items"

    forecast_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("forecasts.id"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    period: Mapped[str] = mapped_column(String(7), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))

    forecast: Mapped[Forecast] = relationship(back_populates="forecast_items")

    __table_args__ = (
        Index("ix_fli_forecast_period", "forecast_id", "period"),
    )
