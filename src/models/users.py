"""User, role, and permission models for RBAC.

Access levels:
- Division Leader: Full access to all LASI entities
- VP of Sales (Intrua/LFG): Full access to their RIA only
- VP of Operations (Intrua/LFG): Full access to their RIA only
- CIO: Investment Division + read-only RIA investment data
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class RoleType(str, enum.Enum):
    """Predefined role types matching organizational structure."""

    DIVISION_LEADER = "division_leader"
    VP_SALES_INTRUA = "vp_sales_intrua"
    VP_OPS_INTRUA = "vp_ops_intrua"
    VP_SALES_LFG = "vp_sales_lfg"
    VP_OPS_LFG = "vp_ops_lfg"
    CIO = "cio"
    ADMIN = "admin"
    VIEWER = "viewer"


class Permission(str, enum.Enum):
    """Granular permissions for the system."""

    # Entity access
    VIEW_ALL_ENTITIES = "view_all_entities"
    VIEW_INTRUA = "view_intrua"
    VIEW_LFG = "view_lfg"
    VIEW_SECURITIES = "view_securities"
    VIEW_INVESTMENTS = "view_investments"

    # Data access
    VIEW_REVENUE = "view_revenue"
    VIEW_EXPENSES = "view_expenses"
    VIEW_COMPENSATION = "view_compensation"
    VIEW_ADVISOR_DETAIL = "view_advisor_detail"
    VIEW_PNL = "view_pnl"
    VIEW_INTERCOMPANY = "view_intercompany"
    VIEW_LCM_REVENUE = "view_lcm_revenue"

    # Actions
    MANAGE_BUDGETS = "manage_budgets"
    MANAGE_FORECASTS = "manage_forecasts"
    MANAGE_SCENARIOS = "manage_scenarios"
    MANAGE_MNA = "manage_mna"
    MANAGE_USERS = "manage_users"
    MANAGE_REPORTS = "manage_reports"
    EXPORT_DATA = "export_data"


class User(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """System user with role-based access."""

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(500), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role_type: Mapped[RoleType] = mapped_column(Enum(RoleType), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Entity-level access restriction
    restricted_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"),
        comment="If set, user can only access this entity and its children",
    )

    # Relationships
    role_permissions: Mapped[list["RolePermission"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Role(Base, UUIDMixin, TimestampMixin):
    """Role definition with description."""

    __tablename__ = "roles"

    role_type: Mapped[RoleType] = mapped_column(Enum(RoleType), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class RolePermission(Base, UUIDMixin, TimestampMixin):
    """Maps permissions to users (supports per-user overrides)."""

    __tablename__ = "role_permissions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    permission: Mapped[Permission] = mapped_column(Enum(Permission), nullable=False)
    is_granted: Mapped[bool] = mapped_column(Boolean, default=True)
    entity_scope_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"),
        comment="If set, permission applies only to this entity",
    )

    user: Mapped[User] = relationship(back_populates="role_permissions")

    __table_args__ = (
        Index("ix_rp_user_perm", "user_id", "permission"),
    )
