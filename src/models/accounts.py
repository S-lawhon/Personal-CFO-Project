"""Chart of accounts and general ledger models."""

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


class AccountType(str, enum.Enum):
    """Standard account types."""

    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class ChartOfAccount(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Chart of accounts by entity, supporting mapping over time
    for historical normalization.
    """

    __tablename__ = "chart_of_accounts"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    account_number: Mapped[str] = mapped_column(String(50), nullable=False)
    account_name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_type: Mapped[AccountType] = mapped_column(Enum(AccountType), nullable=False)
    parent_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chart_of_accounts.id")
    )
    netsuite_account_id: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[str | None] = mapped_column(Text)
    effective_from: Mapped[date | None] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date)
    mapped_to_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chart_of_accounts.id"),
        comment="For historical normalization: maps old account to current equivalent",
    )

    # Relationships
    entity: Mapped["Entity"] = relationship("Entity")
    parent_account: Mapped["ChartOfAccount | None"] = relationship(
        "ChartOfAccount", remote_side="ChartOfAccount.id", foreign_keys=[parent_account_id]
    )

    __table_args__ = (
        Index("ix_coa_entity_account", "entity_id", "account_number"),
    )


class GeneralLedgerEntry(Base, UUIDMixin, TimestampMixin):
    """
    General ledger entries synced from NetSuite.
    Core financial data for all reporting and analytics.
    """

    __tablename__ = "general_ledger"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    sub_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sub_entities.id")
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chart_of_accounts.id"), nullable=False
    )
    posting_date: Mapped[date] = mapped_column(Date, nullable=False)
    period: Mapped[str] = mapped_column(
        String(7), nullable=False, comment="YYYY-MM format for period grouping"
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    debit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    credit: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    memo: Mapped[str | None] = mapped_column(Text)
    netsuite_transaction_id: Mapped[str | None] = mapped_column(String(100))
    netsuite_line_id: Mapped[str | None] = mapped_column(String(100))
    is_intercompany: Mapped[bool] = mapped_column(Boolean, default=False)
    is_elimination: Mapped[bool] = mapped_column(Boolean, default=False)
    is_normalized: Mapped[bool] = mapped_column(
        Boolean, default=False, comment="True if this entry was transformed during normalization"
    )
    source_system: Mapped[str] = mapped_column(String(50), default="netsuite")

    # Relationships
    entity: Mapped["Entity"] = relationship("Entity", back_populates="gl_entries")
    account: Mapped[ChartOfAccount] = relationship("ChartOfAccount")

    __table_args__ = (
        Index("ix_gl_entity_period", "entity_id", "period"),
        Index("ix_gl_posting_date", "posting_date"),
        Index("ix_gl_account", "account_id", "period"),
        Index("ix_gl_sub_entity", "sub_entity_id", "period"),
    )
