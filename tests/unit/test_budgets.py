"""Tests for budget and forecasting services."""

from decimal import Decimal

from src.services.budgets import BudgetService, ForecastService


class TestBudgetService:
    def setup_method(self):
        self.service = BudgetService()

    def test_create_entity_budget(self):
        revenue = [Decimal("1000000")] * 12
        expenses = [Decimal("300000")] * 12
        compensation = [Decimal("500000")] * 12

        result = self.service.create_entity_budget(
            entity_id="intrua",
            fiscal_year=2026,
            revenue_by_month=revenue,
            expense_by_month=expenses,
            compensation_by_month=compensation,
        )
        assert result.fiscal_year == 2026
        assert result.total_revenue == 12000000.0
        assert result.total_expenses == 3600000.0
        assert result.total_compensation == 6000000.0
        # LNS = 12M * 4.5% = 540K
        assert result.lns_charge == 540000.0
        # Net = 12M - 3.6M - 6M - 540K = 1860000
        assert result.net_income == 1860000.0
        assert len(result.line_items) == 12

    def test_budget_variance_favorable(self):
        result = self.service.calculate_budget_variance(
            budget_amount=Decimal("1000000"),
            actual_amount=Decimal("1100000"),
        )
        assert result["variance"] == 100000.0
        assert result["variance_pct"] == 10.0
        assert result["favorable"] is True

    def test_budget_variance_unfavorable(self):
        result = self.service.calculate_budget_variance(
            budget_amount=Decimal("1000000"),
            actual_amount=Decimal("900000"),
        )
        assert result["variance"] == -100000.0
        assert result["favorable"] is False

    def test_advisor_budget_intrua_w2(self):
        result = self.service.create_advisor_budget(
            advisor_id="adv1",
            entity_id="intrua",
            fiscal_year=2026,
            comp_structure="intrua_w2",
            gdc_target=Decimal("1000000"),
            base_salary=Decimal("100000"),
            growth_target_pct=Decimal("0.10"),
        )
        assert result["target_total_comp"] == 200000.0
        assert result["expected_trueup"] == 100000.0

    def test_advisor_budget_lfg_w2(self):
        result = self.service.create_advisor_budget(
            advisor_id="adv2",
            entity_id="lfg",
            fiscal_year=2026,
            comp_structure="lfg_w2",
            gdc_target=Decimal("1200000"),
        )
        # 30% payout + 20% expense = 50% total
        assert result["production_payout_30pct"] == 360000.0
        assert result["expense_budget_20pct"] == 240000.0
        assert result["total_budget"] == 600000.0
        assert result["payout_cut_trigger"] == 1080000.0

    def test_advisor_budget_lfg_1099(self):
        result = self.service.create_advisor_budget(
            advisor_id="adv3",
            entity_id="lfg",
            fiscal_year=2026,
            comp_structure="lfg_1099",
            gdc_target=Decimal("1000000"),
            estimated_staff_costs=Decimal("150000"),
        )
        assert result["gross_payout_75pct"] == 750000.0
        assert result["net_payout"] == 600000.0


class TestForecastService:
    def setup_method(self):
        self.service = ForecastService()

    def test_rolling_forecast(self):
        result = self.service.generate_rolling_forecast(
            base_revenue=Decimal("120000000"),
            base_expenses=Decimal("96000000"),
            growth_rate=Decimal("0.05"),
            periods=12,
        )
        assert result.scenario == "base"
        assert len(result.periods) == 12
        assert len(result.revenue_forecast) == 12
        # Revenue should be increasing over time
        assert result.revenue_forecast[-1] > result.revenue_forecast[0]

    def test_reforecast_on_lcm_carry(self):
        base_forecast = self.service.generate_rolling_forecast(
            base_revenue=Decimal("120000000"),
            base_expenses=Decimal("96000000"),
        )
        adjusted = self.service.reforecast_on_event(
            current_forecast=base_forecast,
            event_type="lcm_carry_received",
            event_data={"amount": 6000000},
        )
        assert adjusted.scenario == "reforecast_lcm_carry"
        # Revenue should be higher
        assert adjusted.revenue_forecast[0] > base_forecast.revenue_forecast[0]

    def test_reforecast_on_advisor_loss(self):
        base_forecast = self.service.generate_rolling_forecast(
            base_revenue=Decimal("120000000"),
            base_expenses=Decimal("96000000"),
        )
        adjusted = self.service.reforecast_on_event(
            current_forecast=base_forecast,
            event_type="advisor_departure",
            event_data={"annual_revenue_loss": 2000000},
        )
        assert adjusted.scenario == "reforecast_advisor_loss"
        assert adjusted.revenue_forecast[0] < base_forecast.revenue_forecast[0]
