"""Budget and forecast API routes."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, Query

from src.api.deps import get_current_user, require_permission
from src.schemas.budgets import (
    AdvisorBudgetCreate,
    BudgetCreate,
    BudgetResponse,
    BudgetVarianceRequest,
    ForecastRequest,
    ForecastResponse,
    ReforecastRequest,
)
from src.services.budgets import BudgetService, ForecastService

router = APIRouter(prefix="/budgets", tags=["budgets & forecasts"])
budget_service = BudgetService()
forecast_service = ForecastService()


@router.post("/", response_model=BudgetResponse)
async def create_budget(
    request: BudgetCreate,
    current_user: dict = Depends(require_permission("manage_budgets")),
):
    """Create entity-level annual budget."""
    result = budget_service.create_entity_budget(
        entity_id=str(request.entity_id),
        fiscal_year=request.fiscal_year,
        revenue_by_month=[Decimal(str(r)) for r in request.revenue_by_month],
        expense_by_month=[Decimal(str(e)) for e in request.expense_by_month],
        compensation_by_month=[Decimal(str(c)) for c in request.compensation_by_month],
        lns_rate=Decimal(str(request.lns_rate)),
    )
    return result


@router.get("/")
async def list_budgets(
    entity_id: uuid.UUID | None = None,
    fiscal_year: int | None = None,
    current_user: dict = Depends(require_permission("manage_budgets")),
):
    """List budgets with optional filtering."""
    return []


@router.get("/{budget_id}")
async def get_budget(
    budget_id: uuid.UUID,
    current_user: dict = Depends(require_permission("manage_budgets")),
):
    """Get budget details with line items."""
    return {}


@router.post("/variance")
async def calculate_variance(
    request: BudgetVarianceRequest,
    current_user: dict = Depends(require_permission("manage_budgets")),
):
    """Calculate budget vs actual variance."""
    result = budget_service.calculate_budget_variance(
        Decimal(str(request.budget_amount)),
        Decimal(str(request.actual_amount)),
    )
    return result


@router.post("/advisor-budget")
async def create_advisor_budget(
    request: AdvisorBudgetCreate,
    current_user: dict = Depends(require_permission("manage_budgets")),
):
    """Create advisor-level budget based on comp structure."""
    result = budget_service.create_advisor_budget(
        advisor_id=str(request.advisor_id),
        entity_id=str(request.entity_id),
        fiscal_year=request.fiscal_year,
        comp_structure=request.comp_structure,
        gdc_target=Decimal(str(request.gdc_target)),
        **request.additional_params,
    )
    return result


# Forecast routes
@router.post("/forecasts", response_model=ForecastResponse)
async def create_forecast(
    request: ForecastRequest,
    current_user: dict = Depends(require_permission("manage_forecasts")),
):
    """Generate rolling forecast."""
    result = forecast_service.generate_rolling_forecast(
        base_revenue=Decimal(str(request.base_revenue)),
        base_expenses=Decimal(str(request.base_expenses)),
        growth_rate=Decimal(str(request.growth_rate)),
        lns_rate=Decimal(str(request.lns_rate)),
        periods=request.periods,
        scenario=request.scenario,
    )
    return result


@router.post("/forecasts/reforecast")
async def trigger_reforecast(
    request: ReforecastRequest,
    current_user: dict = Depends(require_permission("manage_forecasts")),
):
    """Trigger reforecast based on a material event."""
    return {"message": f"Reforecast triggered for event: {request.event_type}"}


@router.get("/forecasts")
async def list_forecasts(
    entity_id: uuid.UUID | None = None,
    scenario: str | None = None,
    current_user: dict = Depends(require_permission("manage_forecasts")),
):
    """List available forecasts."""
    return []
