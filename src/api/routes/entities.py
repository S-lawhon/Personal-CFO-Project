"""Entity management API routes."""

import uuid

from fastapi import APIRouter, Depends, HTTPException

from src.api.deps import get_current_user, require_permission
from src.schemas.entities import (
    EntityCreate,
    EntityResponse,
    EntityUpdate,
    SubEntityCreate,
    SubEntityResponse,
)

router = APIRouter(prefix="/entities", tags=["entities"])


@router.get("/", response_model=list[EntityResponse])
async def list_entities(
    entity_type: str | None = None,
    current_user: dict = Depends(get_current_user),
):
    """List all entities the current user has access to."""
    # In production, this would query the database with RBAC filtering
    return []


@router.post("/", response_model=EntityResponse)
async def create_entity(
    entity: EntityCreate,
    current_user: dict = Depends(require_permission("manage_users")),
):
    """Create a new entity (admin only)."""
    return {"message": "Entity created"}


@router.get("/{entity_id}", response_model=EntityResponse)
async def get_entity(
    entity_id: uuid.UUID,
    current_user: dict = Depends(get_current_user),
):
    """Get entity details by ID."""
    return {}


@router.put("/{entity_id}", response_model=EntityResponse)
async def update_entity(
    entity_id: uuid.UUID,
    entity: EntityUpdate,
    current_user: dict = Depends(require_permission("manage_users")),
):
    """Update entity details."""
    return {}


@router.get("/hierarchy", response_model=list[EntityResponse])
async def get_entity_hierarchy(
    current_user: dict = Depends(get_current_user),
):
    """Get full entity hierarchy with children and sub-entities."""
    return []


# Sub-entity routes
@router.post("/sub-entities", response_model=SubEntityResponse)
async def create_sub_entity(
    sub_entity: SubEntityCreate,
    current_user: dict = Depends(require_permission("manage_mna")),
):
    """Create a new sub-entity (acquisition tracking)."""
    return {}


@router.get("/{entity_id}/sub-entities", response_model=list[SubEntityResponse])
async def list_sub_entities(
    entity_id: uuid.UUID,
    current_user: dict = Depends(get_current_user),
):
    """List sub-entities for an entity."""
    return []
