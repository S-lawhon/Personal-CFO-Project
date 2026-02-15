"""Seed script to populate the LASI division entity hierarchy.

Run this after initial database migration to set up the organizational structure.
"""

LASI_HIERARCHY = {
    "name": "LASI Division",
    "entity_type": "division",
    "children": [
        {
            "name": "Larson Financial Group",
            "legal_name": "Larson Financial Group, LLC",
            "entity_type": "ria",
            "sub_entities": [
                {"name": "LFG Core", "is_core": True},
            ],
        },
        {
            "name": "Intrua Financial Group",
            "legal_name": "Intrua Financial Group, LLC",
            "entity_type": "ria",
            "sub_entities": [
                {"name": "Intrua Core", "is_core": True},
            ],
        },
        {
            "name": "Larson Financial Securities",
            "legal_name": "Larson Financial Securities, LLC",
            "entity_type": "broker_dealer",
        },
        {
            "name": "Investments Division",
            "entity_type": "investment_division",
        },
    ],
}

DEFAULT_ROLES = [
    {
        "role_type": "division_leader",
        "name": "Division Leader",
        "description": "Full access to all LASI entities and tools",
    },
    {
        "role_type": "vp_sales_intrua",
        "name": "VP of Sales - Intrua",
        "description": "Full access to Intrua Financial Group only",
    },
    {
        "role_type": "vp_ops_intrua",
        "name": "VP of Operations - Intrua",
        "description": "Operational access to Intrua Financial Group only",
    },
    {
        "role_type": "vp_sales_lfg",
        "name": "VP of Sales - LFG",
        "description": "Full access to Larson Financial Group only",
    },
    {
        "role_type": "vp_ops_lfg",
        "name": "VP of Operations - LFG",
        "description": "Operational access to Larson Financial Group only",
    },
    {
        "role_type": "cio",
        "name": "Chief Investment Officer",
        "description": "Access to Investment Division and read-only RIA investment data",
    },
]

DEFAULT_ALERT_RULES = [
    {
        "name": "LFG W2 Expense Approaching Limit",
        "alert_type": "expense_threshold",
        "severity": "warning",
        "description": "Alert when LFG W2 advisor expenses approach 20% budget limit",
        "condition_config": {"threshold_pct": 80},
    },
    {
        "name": "LFG W2 Budget Shortfall - Payout Cut",
        "alert_type": "budget_shortfall",
        "severity": "critical",
        "description": "Alert when LFG W2 advisor production falls below trigger for payout cut",
        "condition_config": {"trigger_pct": 90},
    },
    {
        "name": "LCM Carried Interest Received",
        "alert_type": "lcm_carry_received",
        "severity": "info",
        "description": "Alert when LCM carried interest is received, trigger reforecasting",
    },
    {
        "name": "Intrua 1099 Tier Change",
        "alert_type": "tier_change",
        "severity": "info",
        "description": "Alert when Intrua 1099 advisor GDC crosses tier threshold",
        "condition_config": {"tier_1": 1000000, "tier_2": 2000000},
    },
    {
        "name": "Intrua W2 Growth Target Miss",
        "alert_type": "growth_target_miss",
        "severity": "warning",
        "description": "Alert when Intrua W2 advisor is not on track for growth target",
    },
]

DEFAULT_REPORT_SCHEDULES = [
    {
        "name": "LASI Division Weekly Summary",
        "report_type": "division_summary",
        "frequency": "weekly",
        "format": "pdf",
    },
    {
        "name": "Intrua Weekly Report",
        "report_type": "entity_report",
        "frequency": "weekly",
        "format": "pdf",
    },
    {
        "name": "LFG Weekly Report",
        "report_type": "entity_report",
        "frequency": "weekly",
        "format": "pdf",
    },
    {
        "name": "Advisor Performance Weekly",
        "report_type": "advisor_performance",
        "frequency": "weekly",
        "format": "excel",
    },
    {
        "name": "Intercompany Monthly Reconciliation",
        "report_type": "intercompany",
        "frequency": "monthly",
        "format": "excel",
    },
    {
        "name": "Risk & Alert Weekly Summary",
        "report_type": "risk_alert",
        "frequency": "weekly",
        "format": "pdf",
    },
]


if __name__ == "__main__":
    print("LASI Division Entity Hierarchy:")
    print(f"  {LASI_HIERARCHY['name']}")
    for child in LASI_HIERARCHY["children"]:
        print(f"    ├── {child['name']} ({child['entity_type']})")
        for sub in child.get("sub_entities", []):
            print(f"    │   └── {sub['name']}")
    print(f"\nRoles: {len(DEFAULT_ROLES)}")
    print(f"Alert Rules: {len(DEFAULT_ALERT_RULES)}")
    print(f"Report Schedules: {len(DEFAULT_REPORT_SCHEDULES)}")
