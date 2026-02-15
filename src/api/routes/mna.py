"""M&A deal pipeline and valuation API routes."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends

from src.api.deps import get_current_user, require_permission
from src.schemas.mna import (
    DealCreate,
    DealResponse,
    DealUpdate,
    EarnoutScheduleCreate,
    IntegrationMetricCreate,
    IntegrationModelRequest,
    ValuationRequest,
    ValuationResponse,
)
from src.services.mna import MnAService

router = APIRouter(prefix="/mna", tags=["m&a"])
mna_service = MnAService()


@router.get("/deals", response_model=list[DealResponse])
async def list_deals(
    stage: str | None = None,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """List all M&A deals in pipeline."""
    return []


@router.post("/deals", response_model=DealResponse)
async def create_deal(
    deal: DealCreate,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Create a new M&A deal in pipeline."""
    return {}


@router.get("/deals/{deal_id}", response_model=DealResponse)
async def get_deal(
    deal_id: uuid.UUID,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Get deal details."""
    return {}


@router.put("/deals/{deal_id}", response_model=DealResponse)
async def update_deal(
    deal_id: uuid.UUID,
    deal: DealUpdate,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Update deal stage or details."""
    return {}


@router.post("/valuations/comprehensive")
async def run_comprehensive_valuation(
    request: ValuationRequest,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Run all valuation methodologies for a target."""
    results = mna_service.comprehensive_valuation(
        annual_revenue=Decimal(str(request.annual_revenue)),
        ebitda=Decimal(str(request.ebitda)),
        total_aum=Decimal(str(request.total_aum)),
        revenue_multiple=Decimal(str(request.revenue_multiple)),
        ebitda_multiple=Decimal(str(request.ebitda_multiple)),
    )
    return {
        name: {
            "methodology": v.methodology,
            "basis_amount": v.basis_amount,
            "multiple": v.multiple,
            "implied_value": v.implied_value,
            "adjustments": v.adjustments,
            "adjusted_value": v.adjusted_value,
            "assumptions": v.assumptions,
        }
        for name, v in results.items()
    }


@router.post("/integration-model")
async def run_integration_model(
    request: IntegrationModelRequest,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Model post-acquisition integration financials."""
    result = mna_service.integration.model_integration(
        target_name=request.target_name,
        purchase_price=Decimal(str(request.purchase_price)),
        target_revenue=Decimal(str(request.target_revenue)),
        target_expenses=Decimal(str(request.target_expenses)),
        target_advisor_count=request.target_advisor_count,
        acquiring_entity=request.acquiring_entity,
        comp_structure_target=request.comp_structure_target,
        lns_rate=Decimal(str(request.lns_rate)),
    )
    return {
        "target_name": result.target_name,
        "purchase_price": result.purchase_price,
        "integration_costs": result.integration_costs,
        "year_1_projections": result.year_1_projections,
        "year_3_projections": result.year_3_projections,
        "roi_analysis": result.roi_analysis,
        "synergies": result.synergies,
    }


@router.post("/deals/{deal_id}/earnout-schedule")
async def add_earnout_payment(
    deal_id: uuid.UUID,
    schedule: EarnoutScheduleCreate,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Add earnout payment to schedule."""
    return {}


@router.get("/deals/{deal_id}/earnout-schedule")
async def get_earnout_schedule(
    deal_id: uuid.UUID,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Get earnout payment schedule for a deal."""
    return []


@router.post("/deals/{deal_id}/integration-metrics")
async def add_integration_metric(
    deal_id: uuid.UUID,
    metric: IntegrationMetricCreate,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Track post-acquisition integration metric."""
    return {}


@router.get("/deals/{deal_id}/integration-metrics")
async def get_integration_metrics(
    deal_id: uuid.UUID,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Get all integration metrics for a deal."""
    return []
