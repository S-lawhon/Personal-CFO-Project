"""Integration management API routes for NetSuite and Pandia."""

from datetime import date

from fastapi import APIRouter, Depends, Query

from src.api.deps import require_permission
from src.integrations.netsuite import NetSuiteSyncService
from src.integrations.pandia import PandiaSyncService

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.post("/netsuite/sync")
async def sync_netsuite(
    entity_netsuite_ids: list[str],
    start_date: date,
    end_date: date,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Trigger NetSuite data sync for specified entities."""
    service = NetSuiteSyncService()
    results = await service.full_sync(entity_netsuite_ids, start_date, end_date)
    return {"status": "completed", "results": results}


@router.post("/netsuite/sync-coa")
async def sync_chart_of_accounts(
    entity_netsuite_id: str,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Sync chart of accounts for a specific entity."""
    service = NetSuiteSyncService()
    result = await service.sync_chart_of_accounts(entity_netsuite_id)
    return result


@router.post("/pandia/sync-gdc")
async def sync_pandia_gdc(
    start_date: date,
    end_date: date,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Sync advisor GDC data from Pandia."""
    service = PandiaSyncService()
    result = await service.sync_advisor_gdc(start_date, end_date)
    return result


@router.post("/pandia/sync-lcm")
async def sync_lcm_carried_interest(
    fiscal_year: int,
    current_user: dict = Depends(require_permission("view_lcm_revenue")),
):
    """Sync LCM carried interest data from Pandia."""
    service = PandiaSyncService()
    result = await service.sync_lcm_carried_interest(fiscal_year)
    return result


@router.post("/pandia/sync-commissions")
async def sync_commissions(
    start_date: date,
    end_date: date,
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Sync commission detail for reconciliation."""
    service = PandiaSyncService()
    result = await service.sync_commissions(start_date, end_date)
    return result


@router.get("/status")
async def get_integration_status(
    current_user: dict = Depends(require_permission("manage_reports")),
):
    """Get current status of all integrations."""
    return {
        "netsuite": {
            "status": "configured" if True else "not_configured",
            "last_sync": None,
        },
        "pandia": {
            "status": "configured" if True else "not_configured",
            "last_sync": None,
        },
    }
