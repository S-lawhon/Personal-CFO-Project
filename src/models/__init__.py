"""SQLAlchemy models for the Personal CFO system."""

from src.models.base import Base
from src.models.entities import Entity, EntityType, SubEntity
from src.models.accounts import ChartOfAccount, GeneralLedgerEntry
from src.models.advisors import (
    Advisor,
    AdvisorType,
    CompensationStructure,
    IntuaW2Compensation,
    Intua1099Compensation,
    LFGW2Compensation,
    LFG1099Compensation,
    CorporateLeadCompensation,
    StaffAllocation,
)
from src.models.revenue import RevenueRecord, RevenueType, LCMRevenue, LCMRevenueType
from src.models.intercompany import IntercompanyTransaction, LNSCharge
from src.models.budgets import Budget, BudgetLineItem, Forecast, ForecastScenario
from src.models.mna import (
    MnaDeal,
    DealStage,
    ValuationModel,
    EarnoutSchedule,
    IntegrationMetric,
)
from src.models.users import User, Role, Permission, RolePermission
from src.models.reports import ReportSchedule, ReportRun, AlertRule, Alert
from src.models.historical import NormalizationRule, NormalizationLog, HistoricalMapping

__all__ = [
    "Base",
    "Entity",
    "EntityType",
    "SubEntity",
    "ChartOfAccount",
    "GeneralLedgerEntry",
    "Advisor",
    "AdvisorType",
    "CompensationStructure",
    "IntuaW2Compensation",
    "Intua1099Compensation",
    "LFGW2Compensation",
    "LFG1099Compensation",
    "CorporateLeadCompensation",
    "StaffAllocation",
    "RevenueRecord",
    "RevenueType",
    "LCMRevenue",
    "LCMRevenueType",
    "IntercompanyTransaction",
    "LNSCharge",
    "Budget",
    "BudgetLineItem",
    "Forecast",
    "ForecastScenario",
    "MnaDeal",
    "DealStage",
    "ValuationModel",
    "EarnoutSchedule",
    "IntegrationMetric",
    "User",
    "Role",
    "Permission",
    "RolePermission",
    "ReportSchedule",
    "ReportRun",
    "AlertRule",
    "Alert",
    "NormalizationRule",
    "NormalizationLog",
    "HistoricalMapping",
]
