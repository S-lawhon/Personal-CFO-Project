"""Role-based access control service.

Implements entity-level access control:
- Division Leader: Full access to all LASI entities
- VP Sales/Ops Intrua: Intrua entities only
- VP Sales/Ops LFG: LFG entities only
- CIO: Investment Division + read-only RIA investment data
"""

from typing import Any


# Default role-permission mappings
ROLE_PERMISSIONS: dict[str, list[str]] = {
    "division_leader": [
        "view_all_entities",
        "view_intrua",
        "view_lfg",
        "view_securities",
        "view_investments",
        "view_revenue",
        "view_expenses",
        "view_compensation",
        "view_advisor_detail",
        "view_pnl",
        "view_intercompany",
        "view_lcm_revenue",
        "manage_budgets",
        "manage_forecasts",
        "manage_scenarios",
        "manage_mna",
        "manage_users",
        "manage_reports",
        "export_data",
    ],
    "vp_sales_intrua": [
        "view_intrua",
        "view_revenue",
        "view_advisor_detail",
        "export_data",
    ],
    "vp_ops_intrua": [
        "view_intrua",
        "view_revenue",
        "view_expenses",
        "view_compensation",
        "view_advisor_detail",
        "manage_budgets",
        "export_data",
    ],
    "vp_sales_lfg": [
        "view_lfg",
        "view_revenue",
        "view_advisor_detail",
        "export_data",
    ],
    "vp_ops_lfg": [
        "view_lfg",
        "view_revenue",
        "view_expenses",
        "view_compensation",
        "view_advisor_detail",
        "manage_budgets",
        "export_data",
    ],
    "cio": [
        "view_investments",
        "view_revenue",
        "export_data",
    ],
    "admin": [
        "view_all_entities",
        "view_intrua",
        "view_lfg",
        "view_securities",
        "view_investments",
        "manage_users",
        "manage_reports",
    ],
    "viewer": [
        "view_revenue",
    ],
}

# Entity access mapping (which roles can see which entities)
ENTITY_ACCESS: dict[str, list[str]] = {
    "division_leader": ["lasi", "intrua", "lfg", "securities", "investments"],
    "vp_sales_intrua": ["intrua"],
    "vp_ops_intrua": ["intrua"],
    "vp_sales_lfg": ["lfg"],
    "vp_ops_lfg": ["lfg"],
    "cio": ["investments"],
    "admin": ["lasi", "intrua", "lfg", "securities", "investments"],
    "viewer": [],
}


class RBACService:
    """Role-based access control enforcement."""

    def get_role_permissions(self, role_type: str) -> list[str]:
        """Get all permissions for a role."""
        return ROLE_PERMISSIONS.get(role_type, [])

    def get_entity_access(self, role_type: str) -> list[str]:
        """Get entity access list for a role."""
        return ENTITY_ACCESS.get(role_type, [])

    def check_permission(
        self,
        user_role: str,
        required_permission: str,
        entity_id: str | None = None,
        user_entity_restriction: str | None = None,
    ) -> bool:
        """Check if a user has a specific permission."""
        permissions = self.get_role_permissions(user_role)
        if required_permission not in permissions:
            return False

        # If there's an entity restriction, check entity access
        if entity_id and user_entity_restriction:
            allowed_entities = self.get_entity_access(user_role)
            if entity_id not in allowed_entities:
                return False

        return True

    def filter_entities_for_user(
        self,
        user_role: str,
        all_entities: list[dict],
    ) -> list[dict]:
        """Filter entity list based on user's role access."""
        allowed = self.get_entity_access(user_role)
        if "lasi" in allowed:
            return all_entities  # Division leader sees everything
        return [e for e in all_entities if e.get("entity_key") in allowed]

    def filter_dashboard_data(
        self,
        user_role: str,
        dashboard_data: dict,
    ) -> dict:
        """Filter dashboard data based on role permissions."""
        permissions = self.get_role_permissions(user_role)
        filtered = {}

        if "view_revenue" in permissions:
            filtered["revenue"] = dashboard_data.get("revenue", {})
        if "view_expenses" in permissions:
            filtered["expenses"] = dashboard_data.get("expenses", {})
        if "view_compensation" in permissions:
            filtered["compensation"] = dashboard_data.get("compensation", {})
        if "view_pnl" in permissions:
            filtered["pnl"] = dashboard_data.get("pnl", {})
        if "view_intercompany" in permissions:
            filtered["intercompany"] = dashboard_data.get("intercompany", {})
        if "view_lcm_revenue" in permissions:
            filtered["lcm"] = dashboard_data.get("lcm", {})
        if "view_advisor_detail" in permissions:
            filtered["advisor_detail"] = dashboard_data.get("advisor_detail", {})

        return filtered

    def get_report_distribution(
        self, report_type: str
    ) -> dict[str, list[str]]:
        """Determine who receives which reports based on role."""
        distributions: dict[str, list[str]] = {
            "division_summary": ["division_leader"],
            "intrua_report": ["division_leader", "vp_sales_intrua", "vp_ops_intrua"],
            "lfg_report": ["division_leader", "vp_sales_lfg", "vp_ops_lfg"],
            "securities_report": ["division_leader"],
            "investments_report": ["division_leader", "cio"],
            "advisor_performance": ["division_leader", "vp_sales_intrua", "vp_sales_lfg"],
            "intercompany": ["division_leader"],
            "risk_alerts": ["division_leader"],
        }
        return {report_type: distributions.get(report_type, ["division_leader"])}
