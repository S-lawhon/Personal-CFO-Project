"""Pydantic schemas for report and alert endpoints."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class ReportScheduleCreate(BaseModel):
    name: str
    report_type: str
    frequency: str
    format: str = "pdf"
    entity_scope_id: uuid.UUID | None = None
    recipients: str | None = None
    parameters: dict | None = None


class ReportScheduleResponse(BaseModel):
    id: uuid.UUID
    name: str
    report_type: str
    frequency: str
    format: str
    is_active: bool
    last_run_at: datetime | None
    next_run_at: datetime | None

    model_config = {"from_attributes": True}


class ReportRunResponse(BaseModel):
    id: uuid.UUID
    schedule_id: uuid.UUID
    started_at: datetime
    completed_at: datetime | None
    status: str
    output_path: str | None
    error_message: str | None

    model_config = {"from_attributes": True}


class WeeklyReportRequest(BaseModel):
    report_date: date
    entity_ids: list[uuid.UUID] | None = None


class AlertRuleCreate(BaseModel):
    name: str
    description: str | None = None
    alert_type: str
    severity: str = "warning"
    entity_scope_id: uuid.UUID | None = None
    condition_config: dict | None = None
    notification_recipients: str | None = None


class AlertResponse(BaseModel):
    id: uuid.UUID
    severity: str
    title: str
    message: str
    entity_id: uuid.UUID | None
    advisor_id: uuid.UUID | None
    is_acknowledged: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertAcknowledge(BaseModel):
    acknowledged_by: str
