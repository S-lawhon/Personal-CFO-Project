"""Pydantic schemas for entity-related API endpoints."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class EntityCreate(BaseModel):
    name: str = Field(..., max_length=255)
    legal_name: str | None = None
    entity_type: str
    parent_id: uuid.UUID | None = None
    netsuite_subsidiary_id: str | None = None
    formation_date: date | None = None
    description: str | None = None


class EntityUpdate(BaseModel):
    name: str | None = None
    legal_name: str | None = None
    is_active: bool | None = None
    netsuite_subsidiary_id: str | None = None
    description: str | None = None


class EntityResponse(BaseModel):
    id: uuid.UUID
    name: str
    legal_name: str | None
    entity_type: str
    parent_id: uuid.UUID | None
    netsuite_subsidiary_id: str | None
    is_active: bool
    formation_date: date | None
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class EntityHierarchyResponse(EntityResponse):
    children: list["EntityHierarchyResponse"] = []
    sub_entities: list["SubEntityResponse"] = []


class SubEntityCreate(BaseModel):
    entity_id: uuid.UUID
    name: str = Field(..., max_length=255)
    acquisition_date: date | None = None
    acquisition_price: float | None = None
    earnout_total: float | None = None
    is_core: bool = False
    netsuite_department_id: str | None = None
    notes: str | None = None


class SubEntityResponse(BaseModel):
    id: uuid.UUID
    entity_id: uuid.UUID
    name: str
    acquisition_date: date | None
    acquisition_price: float | None
    earnout_total: float | None
    integration_status: str | None
    is_core: bool
    created_at: datetime

    model_config = {"from_attributes": True}
