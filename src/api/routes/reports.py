"""Report and alert API routes."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query

from src.api.deps import get_current_user, require_permission
from src.schemas.reports import (
    AlertAcknowledge,
    AlertResponse,
    AlertRuleCreate,
    ReportRunResponse,
    ReportScheduleCreate,
    ReportScheduleResponse,
    WeeklyReportRequest,
)
from src.services.reports import ReportExportService, WeeklyReportGenerator

router = APIRouter(prefix="/reports", tags=["reports & alerts"])
report_generator = WeeklyReportGenerator()
export_service = ReportExportService()


@router.post("/weekly/generate")
async def generate_weekly_report(
    request: WeeklyReportRequest,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Generate the full weekly reporting package."""
    # In production, this would query the database for all required data
    reports = report_generator.generate_full_weekly_package(
        report_date=request.report_date,
        division_data={},
        entity_data={},
        advisor_data=[],
        intercompany_data={},
        alerts=[],
    )
    return {
        name: export_service.to_dict(report)
        for name, report in reports.items()
    }


@router.get("/weekly/latest")
async def get_latest_weekly_report(
    current_user: dict = Depends(get_current_user),
):
    """Get the most recent weekly report package."""
    return {}


# Report schedules
@router.post("/schedules", response_model=ReportScheduleResponse)
async def create_report_schedule(
    schedule: ReportScheduleCreate,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Create a new report schedule."""
    return {}


@router.get("/schedules", response_model=list[ReportScheduleResponse])
async def list_report_schedules(
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """List all report schedules."""
    return []


@router.get("/runs", response_model=list[ReportRunResponse])
async def list_report_runs(
    schedule_id: uuid.UUID | None = None,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """List report execution history."""
    return []


# Alert routes
@router.post("/alerts/rules")
async def create_alert_rule(
    rule: AlertRuleCreate,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Create a new alert rule."""
    return {}


@router.get("/alerts/rules")
async def list_alert_rules(
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """List all active alert rules."""
    return []


@router.get("/alerts", response_model=list[AlertResponse])
async def list_alerts(
    severity: str | None = None,
    is_acknowledged: bool | None = None,
    entity_id: uuid.UUID | None = None,
    current_user: dict = Depends(get_current_user),
):
    """List triggered alerts with optional filtering."""
    return []


@router.put("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: uuid.UUID,
    ack: AlertAcknowledge,
    current_user: dict = Depends(get_current_user),
):
    """Acknowledge an alert."""
    return {"message": "Alert acknowledged"}
