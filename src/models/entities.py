"""Entity hierarchy models for LASI Division organizational structure."""

import enum
import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin


class EntityType(str, enum.Enum):
    """Types of entities within LASI division."""

    DIVISION = "division"
    RIA = "ria"
    BROKER_DEALER = "broker_dealer"
    INVESTMENT_DIVISION = "investment_division"
    SUB_ENTITY = "sub_entity"  # Acquisition entities


class Entity(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Represents a legal entity or organizational unit within LASI.

    Hierarchy:
        LASI Division
        ├── Larson Financial Group (RIA)
        │   ├── LFG Core (sub_entity)
        │   └── Acquisition entities (sub_entity)
        ├── Intrua Financial Group (RIA)
        │   ├── Intrua Core (sub_entity)
        │   └── Acquisition entities (sub_entity)
        ├── Larson Financial Securities (broker_dealer)
        └── Investments Division (investment_division)
    """

    __tablename__ = "entities"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(500))
    entity_type: Mapped[EntityType] = mapped_column(Enum(EntityType), nullable=False)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=True
    )
    netsuite_subsidiary_id: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    formation_date: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text)

    # Relationships
    parent: Mapped["Entity | None"] = relationship(
        "Entity", remote_side="Entity.id", back_populates="children"
    )
    children: Mapped[list["Entity"]] = relationship("Entity", back_populates="parent")
    sub_entities: Mapped[list["SubEntity"]] = relationship(
        "SubEntity", back_populates="entity", cascade="all, delete-orphan"
    )
    advisors: Mapped[list] = relationship("Advisor", back_populates="entity")
    gl_entries: Mapped[list] = relationship("GeneralLedgerEntry", back_populates="entity")
    revenue_records: Mapped[list] = relationship("RevenueRecord", back_populates="entity")

    def __repr__(self) -> str:
        return f"<Entity(name='{self.name}', type='{self.entity_type}')>"


class SubEntity(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Tracks individual acquisitions as sub-entities within an RIA.
    Each acquisition is tracked separately for performance monitoring.
    """

    __tablename__ = "sub_entities"

    entity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("entities.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    acquisition_date: Mapped[date | None] = mapped_column(Date)
    acquisition_price: Mapped[float | None] = mapped_column()
    earnout_total: Mapped[float | None] = mapped_column()
    integration_status: Mapped[str | None] = mapped_column(String(50), default="pending")
    is_core: Mapped[bool] = mapped_column(Boolean, default=False)
    netsuite_department_id: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)

    # Relationships
    entity: Mapped[Entity] = relationship("Entity", back_populates="sub_entities")

    def __repr__(self) -> str:
        return f"<SubEntity(name='{self.name}', entity='{self.entity_id}')>"
