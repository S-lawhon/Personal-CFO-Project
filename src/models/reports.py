"""Report scheduling, alert rules, and notification models."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class ReportFrequency(str, enum.Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    ANNUAL = "annual"
    ON_DEMAND = "on_demand"


class ReportFormat(str, enum.Enum):
    PDF = "pdf"
    EXCEL = "excel"
    HTML = "html"
    POWERBI = "powerbi"


class AlertSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class ReportSchedule(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """Defines scheduled report configurations."""

    __tablename__ = "report_schedules"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    report_type: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="division_summary, entity_report, advisor_performance, intercompany, risk_alert",
    )
    frequency: Mapped[ReportFrequency] = mapped_column(Enum(ReportFrequency), nullable=False)
    format: Mapped[ReportFormat] = mapped_column(
        Enum(ReportFormat), default=ReportFormat.PDF
    )
    entity_scope_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"),
        comment="Which entity this report covers",
    )
    recipients: Mapped[str | None] = mapped_column(
        Text, comment="Comma-separated email addresses"
    )
    parameters: Mapped[dict | None] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    runs: Mapped[list["ReportRun"]] = relationship(
        back_populates="schedule", cascade="all, delete-orphan"
    )


class ReportRun(Base, UUIDMixin, TimestampMixin):
    """Tracks individual report execution runs."""

    __tablename__ = "report_runs"

    schedule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("report_schedules.id"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(50), default="running")
    output_path: Mapped[str | None] = mapped_column(String(500))
    error_message: Mapped[str | None] = mapped_column(Text)
    row_count: Mapped[int | None] = mapped_column(Integer)

    schedule: Mapped[ReportSchedule] = relationship(back_populates="runs")

    __table_args__ = (
        Index("ix_rr_schedule_status", "schedule_id", "status"),
    )


class AlertRule(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Configurable alert rules for monitoring.
    Examples:
    - Advisor expenses approaching 20% limit (LFG W2)
    - Production below budget triggering payout cut (LFG W2)
    - LCM carried interest received (trigger reforecast)
    - Advisor GDC crossing tier threshold (Intrua 1099)
    """

    __tablename__ = "alert_rules"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    alert_type: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="expense_threshold, budget_shortfall, lcm_carry_received, tier_change, etc.",
    )
    severity: Mapped[AlertSeverity] = mapped_column(
        Enum(AlertSeverity), default=AlertSeverity.WARNING
    )
    entity_scope_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id")
    )
    condition_config: Mapped[dict | None] = mapped_column(
        JSON, comment="Threshold and condition parameters"
    )
    notification_recipients: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    alerts: Mapped[list["Alert"]] = relationship(
        back_populates="rule", cascade="all, delete-orphan"
    )


class Alert(Base, UUIDMixin, TimestampMixin):
    """Triggered alert instances."""

    __tablename__ = "alerts"

    rule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("alert_rules.id"), nullable=False
    )
    severity: Mapped[AlertSeverity] = mapped_column(Enum(AlertSeverity), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id")
    )
    advisor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("advisors.id")
    )
    data: Mapped[dict | None] = mapped_column(JSON)
    is_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[str | None] = mapped_column(String(200))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    rule: Mapped[AlertRule] = relationship(back_populates="alerts")

    __table_args__ = (
        Index("ix_alert_severity", "severity", "is_acknowledged"),
        Index("ix_alert_entity", "entity_id"),
    )
