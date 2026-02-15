"""Pydantic schemas for advisor-related API endpoints."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class AdvisorCreate(BaseModel):
    entity_id: uuid.UUID
    sub_entity_id: uuid.UUID | None = None
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    advisor_type: str
    compensation_structure: str
    crd_number: str | None = None
    pandia_advisor_id: str | None = None
    hire_date: date | None = None


class AdvisorUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    advisor_type: str | None = None
    compensation_structure: str | None = None
    is_active: bool | None = None
    termination_date: date | None = None


class AdvisorResponse(BaseModel):
    id: uuid.UUID
    entity_id: uuid.UUID
    sub_entity_id: uuid.UUID | None
    first_name: str
    last_name: str
    advisor_type: str
    compensation_structure: str
    crd_number: str | None
    pandia_advisor_id: str | None
    hire_date: date | None
    termination_date: date | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class CompensationCalcRequest(BaseModel):
    advisor_id: uuid.UUID
    period: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    gdc_amount: float
    additional_params: dict = {}


class CompensationCalcResponse(BaseModel):
    advisor_id: str
    period: str
    gross_gdc: float
    payout_rate: float
    gross_payout: float
    deductions: float
    net_payout: float
    firm_revenue: float
    details: dict


class StaffAllocationCreate(BaseModel):
    advisor_id: uuid.UUID
    staff_name: str
    staff_role: str
    annual_cost: float
    allocation_pct: float = 1.0
    effective_from: date


class StaffAllocationResponse(BaseModel):
    id: uuid.UUID
    advisor_id: uuid.UUID
    staff_name: str
    staff_role: str
    annual_cost: float
    allocation_pct: float
    effective_from: date
    effective_to: date | None
    is_active: bool

    model_config = {"from_attributes": True}
