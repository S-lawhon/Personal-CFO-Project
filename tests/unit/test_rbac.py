"""Tests for role-based access control."""

from src.services.rbac import RBACService


class TestRBACService:
    def setup_method(self):
        self.rbac = RBACService()

    def test_division_leader_full_access(self):
        perms = self.rbac.get_role_permissions("division_leader")
        assert "view_all_entities" in perms
        assert "manage_mna" in perms
        assert "manage_scenarios" in perms
        assert "view_lcm_revenue" in perms

    def test_vp_sales_intrua_limited_access(self):
        perms = self.rbac.get_role_permissions("vp_sales_intrua")
        assert "view_intrua" in perms
        assert "view_lfg" not in perms
        assert "manage_mna" not in perms
        assert "view_compensation" not in perms

    def test_vp_ops_lfg_limited_access(self):
        perms = self.rbac.get_role_permissions("vp_ops_lfg")
        assert "view_lfg" in perms
        assert "view_intrua" not in perms
        assert "view_compensation" in perms
        assert "manage_budgets" in perms

    def test_cio_investment_access(self):
        perms = self.rbac.get_role_permissions("cio")
        assert "view_investments" in perms
        assert "view_compensation" not in perms
        assert "view_pnl" not in perms

    def test_entity_access_filtering(self):
        intrua_access = self.rbac.get_entity_access("vp_sales_intrua")
        assert "intrua" in intrua_access
        assert "lfg" not in intrua_access

        lfg_access = self.rbac.get_entity_access("vp_ops_lfg")
        assert "lfg" in lfg_access
        assert "intrua" not in lfg_access

    def test_permission_check(self):
        assert self.rbac.check_permission("division_leader", "manage_mna") is True
        assert self.rbac.check_permission("vp_sales_intrua", "manage_mna") is False
        assert self.rbac.check_permission("cio", "view_investments") is True

    def test_filter_entities_for_division_leader(self):
        entities = [
            {"entity_key": "intrua", "name": "Intrua"},
            {"entity_key": "lfg", "name": "LFG"},
            {"entity_key": "securities", "name": "LFS"},
        ]
        filtered = self.rbac.filter_entities_for_user("division_leader", entities)
        assert len(filtered) == 3

    def test_filter_entities_for_vp(self):
        entities = [
            {"entity_key": "intrua", "name": "Intrua"},
            {"entity_key": "lfg", "name": "LFG"},
            {"entity_key": "securities", "name": "LFS"},
        ]
        filtered = self.rbac.filter_entities_for_user("vp_sales_intrua", entities)
        assert len(filtered) == 1
        assert filtered[0]["entity_key"] == "intrua"

    def test_report_distribution(self):
        dist = self.rbac.get_report_distribution("intrua_report")
        assert "division_leader" in dist["intrua_report"]
        assert "vp_sales_intrua" in dist["intrua_report"]
        assert "vp_sales_lfg" not in dist["intrua_report"]
