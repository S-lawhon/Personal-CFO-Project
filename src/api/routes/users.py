"""User management and authentication API routes."""

import uuid

from fastapi import APIRouter, Depends

from src.api.deps import create_access_token, get_current_user, require_permission
from src.schemas.users import Token, UserCreate, UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["users & auth"])


@router.post("/auth/login", response_model=Token)
async def login(email: str, password: str):
    """Authenticate user and return JWT token."""
    # In production, validate against database
    token = create_access_token(user_id="demo-user", role="division_leader")
    return Token(access_token=token)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
):
    """Get current authenticated user details."""
    return {}


@router.get("/", response_model=list[UserResponse])
async def list_users(
    current_user: dict = Depends(require_permission("manage_users")),
):
    """List all users (admin only)."""
    return []


@router.post("/", response_model=UserResponse)
async def create_user(
    user: UserCreate,
    current_user: dict = Depends(require_permission("manage_users")),
):
    """Create a new user with role assignment."""
    return {}


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: uuid.UUID,
    user: UserUpdate,
    current_user: dict = Depends(require_permission("manage_users")),
):
    """Update user details or role."""
    return {}


@router.delete("/{user_id}")
async def deactivate_user(
    user_id: uuid.UUID,
    current_user: dict = Depends(require_permission("manage_users")),
):
    """Deactivate a user account."""
    return {"message": "User deactivated"}
