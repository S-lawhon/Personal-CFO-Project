"""Pydantic schemas for M&A endpoints."""

import uuid
from datetime import date

from pydantic import BaseModel, Field


class DealCreate(BaseModel):
    target_name: str = Field(..., max_length=255)
    target_entity_type: str = "ria"
    acquiring_entity_id: uuid.UUID | None = None
    target_aum: float | None = None
    target_revenue: float | None = None
    target_ebitda: float | None = None
    target_advisor_count: int | None = None
    target_client_count: int | None = None
    expected_close_date: date | None = None
    notes: str | None = None


class DealUpdate(BaseModel):
    stage: str | None = None
    proposed_price: float | None = None
    final_price: float | None = None
    earnout_total: float | None = None
    closing_date: date | None = None
    notes: str | None = None


class DealResponse(BaseModel):
    id: uuid.UUID
    target_name: str
    stage: str
    target_aum: float | None
    target_revenue: float | None
    target_ebitda: float | None
    target_advisor_count: int | None
    proposed_price: float | None
    final_price: float | None
    earnout_total: float | None
    closing_date: date | None
    expected_close_date: date | None

    model_config = {"from_attributes": True}


class ValuationRequest(BaseModel):
    annual_revenue: float
    ebitda: float
    total_aum: float
    revenue_multiple: float = 2.5
    ebitda_multiple: float = 8.0


class ValuationResponse(BaseModel):
    methodologies: dict
    summary: dict


class IntegrationModelRequest(BaseModel):
    target_name: str
    purchase_price: float
    target_revenue: float
    target_expenses: float
    target_advisor_count: int
    acquiring_entity: str
    comp_structure_target: str
    lns_rate: float = 0.045


class EarnoutScheduleCreate(BaseModel):
    deal_id: uuid.UUID
    payment_date: date
    amount: float
    condition: str | None = None


class IntegrationMetricCreate(BaseModel):
    deal_id: uuid.UUID
    metric_date: date
    metric_name: str
    metric_category: str
    target_value: float | None = None
    actual_value: float | None = None
