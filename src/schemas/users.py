"""Pydantic schemas for user and auth endpoints."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str
    role_type: str
    restricted_entity_id: uuid.UUID | None = None


class UserUpdate(BaseModel):
    full_name: str | None = None
    role_type: str | None = None
    is_active: bool | None = None
    restricted_entity_id: uuid.UUID | None = None


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role_type: str
    is_active: bool
    is_superuser: bool
    last_login: datetime | None
    restricted_entity_id: uuid.UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: str
    role: str
    exp: datetime
