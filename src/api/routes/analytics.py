"""Analytics and dashboard API routes."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, Query

from src.api.deps import get_current_user, require_permission
from src.schemas.analytics import (
    DashboardRequest,
    DashboardResponse,
    ProfitabilityRequest,
    RevenueAnalyticsRequest,
    ScenarioRequest,
    ScenarioResponse,
    StressTestRequest,
    StressTestResponse,
)
from src.services.analytics import AnalyticsService
from src.services.scenarios import ScenarioService

router = APIRouter(prefix="/analytics", tags=["analytics"])
analytics_service = AnalyticsService()
scenario_service = ScenarioService()


@router.get("/dashboard/division")
async def get_division_dashboard(
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    current_user: dict = Depends(require_permission("view_all_entities")),
):
    """Get LASI Division consolidated dashboard."""
    return {"level": "division", "period": period}


@router.get("/dashboard/entity/{entity_id}")
async def get_entity_dashboard(
    entity_id: uuid.UUID,
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    current_user: dict = Depends(get_current_user),
):
    """Get entity-level dashboard (Intrua, LFG, etc.)."""
    return {"level": "entity", "entity_id": str(entity_id), "period": period}


@router.get("/dashboard/sub-entity/{sub_entity_id}")
async def get_sub_entity_dashboard(
    sub_entity_id: uuid.UUID,
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    current_user: dict = Depends(get_current_user),
):
    """Get sub-entity dashboard (acquisition tracking)."""
    return {"level": "sub_entity", "sub_entity_id": str(sub_entity_id), "period": period}


@router.get("/dashboard/advisor/{advisor_id}")
async def get_advisor_dashboard(
    advisor_id: uuid.UUID,
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    current_user: dict = Depends(require_permission("view_advisor_detail")),
):
    """Get advisor-level dashboard."""
    return {"level": "advisor", "advisor_id": str(advisor_id), "period": period}


@router.get("/dashboard/investments")
async def get_investments_dashboard(
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    current_user: dict = Depends(require_permission("view_investments")),
):
    """Get Investment Division dashboard."""
    return {"level": "investments", "period": period}


@router.get("/revenue")
async def get_revenue_analytics(
    start_period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    end_period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    entity_id: uuid.UUID | None = None,
    group_by: str = "entity",
    include_lcm: bool = True,
    current_user: dict = Depends(require_permission("view_revenue")),
):
    """Get revenue analytics with flexible grouping."""
    return {}


@router.get("/profitability")
async def get_profitability_analytics(
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    entity_id: uuid.UUID | None = None,
    level: str = "entity",
    current_user: dict = Depends(require_permission("view_pnl")),
):
    """Get profitability analytics at specified level."""
    return {}


@router.get("/compensation")
async def get_compensation_analytics(
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    entity_id: uuid.UUID | None = None,
    current_user: dict = Depends(require_permission("view_compensation")),
):
    """Get compensation summary analytics."""
    return {}


@router.get("/efficiency")
async def get_efficiency_metrics(
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    entity_id: uuid.UUID | None = None,
    current_user: dict = Depends(require_permission("view_all_entities")),
):
    """Get efficiency metrics (revenue per advisor, AUM per advisor, etc.)."""
    return {}


@router.get("/lcm")
async def get_lcm_analytics(
    fiscal_year: int | None = None,
    current_user: dict = Depends(require_permission("view_lcm_revenue")),
):
    """Get LCM revenue dependency analysis."""
    return {}


@router.get("/corporate-leads")
async def get_corporate_leads_analytics(
    period: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    current_user: dict = Depends(require_permission("view_revenue")),
):
    """Get corporate leads (Schwab Network) performance analytics."""
    return {}


# Scenario analysis routes
@router.post("/scenarios/run", response_model=ScenarioResponse)
async def run_scenario(
    request: ScenarioRequest,
    current_user: dict = Depends(require_permission("manage_scenarios")),
):
    """Run a scenario analysis."""
    return {}


@router.post("/scenarios/stress-test")
async def run_stress_test(
    request: StressTestRequest,
    current_user: dict = Depends(require_permission("manage_scenarios")),
):
    """Run comprehensive stress test across all scenario types."""
    results = scenario_service.run_full_stress_test(
        base_revenue=Decimal(str(request.base_revenue)),
        base_expenses=Decimal(str(request.base_expenses)),
        current_aum=Decimal(str(request.current_aum)),
        lns_rate=Decimal(str(request.lns_rate)),
    )
    return {
        name: {
            "scenario_name": r.scenario_name,
            "description": r.description,
            "base_case": r.base_case,
            "scenario_case": r.scenario_case,
            "impact": r.impact,
            "assumptions": r.assumptions,
        }
        for name, r in results.items()
    }


@router.get("/scenarios/lns-sensitivity")
async def lns_sensitivity(
    current_rate: float = 0.045,
    current_user: dict = Depends(require_permission("manage_scenarios")),
):
    """LNS rate change sensitivity analysis."""
    return {}


@router.get("/scenarios/lcm-carry")
async def lcm_carry_scenarios(
    base_revenue: float = Query(...),
    base_expenses: float = Query(...),
    current_user: dict = Depends(require_permission("manage_scenarios")),
):
    """LCM carried interest scenario analysis."""
    results = scenario_service.lcm.model_carried_interest_scenarios(
        Decimal(str(base_revenue)), Decimal(str(base_expenses))
    )
    return {
        name: {
            "scenario_name": r.scenario_name,
            "base_case": r.base_case,
            "scenario_case": r.scenario_case,
            "impact": r.impact,
        }
        for name, r in results.items()
    }
