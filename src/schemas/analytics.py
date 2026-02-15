"""Pydantic schemas for analytics and dashboard endpoints."""

import uuid
from datetime import date

from pydantic import BaseModel, Field


class DashboardRequest(BaseModel):
    entity_id: uuid.UUID | None = None
    period: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    level: str = "division"  # division, entity, sub_entity, advisor


class DashboardResponse(BaseModel):
    level: str
    entity_name: str
    period: str
    metrics: list[dict]
    sub_data: list[dict] = []


class RevenueAnalyticsRequest(BaseModel):
    entity_id: uuid.UUID | None = None
    start_period: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    end_period: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    include_lcm: bool = True
    group_by: str = "entity"  # entity, type, advisor, sub_entity


class ProfitabilityRequest(BaseModel):
    entity_id: uuid.UUID | None = None
    period: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    level: str = "entity"  # entity, advisor, sub_entity


class ScenarioRequest(BaseModel):
    scenario_type: str  # compensation, lns, lcm, market, advisor, acquisition
    parameters: dict = {}


class ScenarioResponse(BaseModel):
    scenario_name: str
    description: str
    base_case: dict
    scenario_case: dict
    impact: dict
    assumptions: list[str] = []


class StressTestRequest(BaseModel):
    base_revenue: float
    base_expenses: float
    current_aum: float
    lns_rate: float = 0.045


class StressTestResponse(BaseModel):
    scenarios: dict[str, ScenarioResponse]
