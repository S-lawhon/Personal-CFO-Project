"""Advisor management and compensation API routes."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends

from src.api.deps import get_current_user, require_permission
from src.schemas.advisors import (
    AdvisorCreate,
    AdvisorResponse,
    AdvisorUpdate,
    CompensationCalcRequest,
    CompensationCalcResponse,
    StaffAllocationCreate,
    StaffAllocationResponse,
)
from src.services.compensation import CompensationService

router = APIRouter(prefix="/advisors", tags=["advisors"])
comp_service = CompensationService()


@router.get("/", response_model=list[AdvisorResponse])
async def list_advisors(
    entity_id: uuid.UUID | None = None,
    advisor_type: str | None = None,
    is_active: bool = True,
    current_user: dict = Depends(get_current_user),
):
    """List advisors with optional filtering."""
    return []


@router.post("/", response_model=AdvisorResponse)
async def create_advisor(
    advisor: AdvisorCreate,
    current_user: dict = Depends(require_permission("manage_users")),
):
    """Create a new advisor record."""
    return {}


@router.get("/{advisor_id}", response_model=AdvisorResponse)
async def get_advisor(
    advisor_id: uuid.UUID,
    current_user: dict = Depends(require_permission("view_advisor_detail")),
):
    """Get advisor details including compensation structure."""
    return {}


@router.put("/{advisor_id}", response_model=AdvisorResponse)
async def update_advisor(
    advisor_id: uuid.UUID,
    advisor: AdvisorUpdate,
    current_user: dict = Depends(require_permission("manage_users")),
):
    """Update advisor details."""
    return {}


@router.post("/calculate-compensation", response_model=CompensationCalcResponse)
async def calculate_compensation(
    request: CompensationCalcRequest,
    current_user: dict = Depends(require_permission("view_compensation")),
):
    """Calculate compensation for an advisor based on their structure."""
    # In production, this would look up the advisor's comp structure
    return {}


@router.get("/{advisor_id}/profitability")
async def get_advisor_profitability(
    advisor_id: uuid.UUID,
    period: str,
    current_user: dict = Depends(require_permission("view_advisor_detail")),
):
    """Get advisor-level profitability metrics."""
    return {}


@router.get("/{advisor_id}/gdc-tracking")
async def get_advisor_gdc_tracking(
    advisor_id: uuid.UUID,
    current_user: dict = Depends(require_permission("view_advisor_detail")),
):
    """Get YTD GDC tracking and tier status for an advisor."""
    return {}


# Staff allocation routes (for LFG 1099 advisors)
@router.post("/{advisor_id}/staff-allocations", response_model=StaffAllocationResponse)
async def create_staff_allocation(
    advisor_id: uuid.UUID,
    allocation: StaffAllocationCreate,
    current_user: dict = Depends(require_permission("view_compensation")),
):
    """Allocate a staff member's cost to a 1099 advisor."""
    return {}


@router.get("/{advisor_id}/staff-allocations", response_model=list[StaffAllocationResponse])
async def list_staff_allocations(
    advisor_id: uuid.UUID,
    current_user: dict = Depends(require_permission("view_compensation")),
):
    """List all staff cost allocations for an advisor."""
    return []


@router.get("/{advisor_id}/net-payout")
async def get_advisor_net_payout(
    advisor_id: uuid.UUID,
    period: str,
    current_user: dict = Depends(require_permission("view_compensation")),
):
    """Calculate net payout after staff cost deductions (LFG 1099)."""
    return {}
