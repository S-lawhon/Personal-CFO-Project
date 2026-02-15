"""Pydantic schemas for budget and forecast endpoints."""

import uuid
from datetime import date

from pydantic import BaseModel, Field


class BudgetCreate(BaseModel):
    entity_id: uuid.UUID
    sub_entity_id: uuid.UUID | None = None
    fiscal_year: int
    name: str
    revenue_by_month: list[float] = Field(..., min_length=12, max_length=12)
    expense_by_month: list[float] = Field(..., min_length=12, max_length=12)
    compensation_by_month: list[float] = Field(..., min_length=12, max_length=12)
    lns_rate: float = 0.045


class BudgetResponse(BaseModel):
    entity_id: str
    fiscal_year: int
    total_revenue: float
    total_expenses: float
    total_compensation: float
    lns_charge: float
    net_income: float
    line_items: list[dict]


class BudgetVarianceRequest(BaseModel):
    budget_amount: float
    actual_amount: float


class ForecastRequest(BaseModel):
    base_revenue: float
    base_expenses: float
    growth_rate: float = 0.05
    lns_rate: float = 0.045
    periods: int = 12
    scenario: str = "base"


class ForecastResponse(BaseModel):
    scenario: str
    periods: list[str]
    revenue_forecast: list[float]
    expense_forecast: list[float]
    net_income_forecast: list[float]
    assumptions: dict


class ReforecastRequest(BaseModel):
    event_type: str  # lcm_carry_received, advisor_departure, acquisition_closing, market_movement
    event_data: dict


class AdvisorBudgetCreate(BaseModel):
    advisor_id: uuid.UUID
    entity_id: uuid.UUID
    fiscal_year: int
    comp_structure: str
    gdc_target: float
    additional_params: dict = {}
