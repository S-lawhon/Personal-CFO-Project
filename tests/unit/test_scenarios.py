"""Tests for scenario analysis and stress testing."""

from decimal import Decimal

from src.services.scenarios import (
    CompensationScenarios,
    LCMScenarios,
    LNSScenarios,
    MarketScenarios,
    ScenarioService,
)


class TestLNSScenarios:
    def setup_method(self):
        self.lns = LNSScenarios()

    def test_rate_increase(self):
        result = self.lns.model_rate_change(
            current_revenue=Decimal("100000000"),
            current_rate=Decimal("0.045"),
            proposed_rate=Decimal("0.050"),
        )
        # Additional charge = 100M * (0.05 - 0.045) = 500000
        assert result.impact["additional_charge"] == 500000.0
        assert result.impact["rate_change_bps"] == 50.0

    def test_breakeven_rate(self):
        result = self.lns.calculate_breakeven_rate(
            revenue=Decimal("100000000"),
            current_expenses=Decimal("80000000"),
            target_net_income=Decimal("10000000"),
        )
        # Available = 100M - 80M - 10M = 10M -> rate = 10%
        assert result["breakeven_rate_pct"] == 10.0


class TestMarketScenarios:
    def setup_method(self):
        self.market = MarketScenarios()

    def test_aum_decline_10pct(self):
        result = self.market.model_aum_decline(
            current_aum=Decimal("10000000000"),
            current_revenue=Decimal("100000000"),
            decline_pct=Decimal("0.10"),
        )
        assert result.scenario_case["aum"] == 9000000000.0
        assert result.scenario_case["revenue"] == 90000000.0

    def test_advisor_departure(self):
        result = self.market.model_advisor_departure(
            advisor_gdc=Decimal("2000000"),
            advisor_payout=Decimal("1500000"),
        )
        assert result.scenario_case["retained_revenue"] == 1400000.0
        assert result.scenario_case["lost_revenue"] == 600000.0


class TestLCMScenarios:
    def setup_method(self):
        self.lcm = LCMScenarios()

    def test_carried_interest_scenarios(self):
        results = self.lcm.model_carried_interest_scenarios(
            base_revenue=Decimal("100000000"),
            base_expenses=Decimal("80000000"),
        )
        assert "no_carry" in results
        assert "high_carry" in results
        assert results["no_carry"].scenario_case["carried_interest"] == 0.0
        assert results["high_carry"].scenario_case["carried_interest"] == 5000000.0

    def test_lcm_relationship_loss(self):
        result = self.lcm.model_lcm_loss(
            current_lcm_fee_revenue=Decimal("1000000"),
            current_lcm_carry=Decimal("3000000"),
            base_revenue=Decimal("100000000"),
        )
        assert result.impact["revenue_loss"] == 4000000.0
        assert result.impact["revenue_loss_pct"] == 4.0


class TestCompensationScenarios:
    def setup_method(self):
        self.comp = CompensationScenarios()

    def test_1099_migration(self):
        legacy_advisors = [
            {"name": "Advisor A", "gdc": 800000, "current_rate": 0.85},
            {"name": "Advisor B", "gdc": 1500000, "current_rate": 0.90},
        ]
        result = self.comp.model_1099_to_tiered_migration(legacy_advisors)
        assert result.impact["advisor_count"] == 2
        # Advisor A: 800K * 0.85 = 680K -> 800K * 0.75 = 600K (saves 80K)
        # Advisor B: 1.5M * 0.90 = 1.35M -> 1.5M * 0.80 = 1.2M (saves 150K)
        assert result.impact["firm_revenue_change"] == 230000.0

    def test_corporate_leads_expansion(self):
        result = self.comp.model_corporate_leads_expansion(
            current_corporate_leads_revenue=Decimal("5000000"),
            projected_new_revenue=Decimal("3000000"),
        )
        # Savings vs standard: 3M * (0.75 - 0.50) = 750K
        assert result.impact["savings_vs_standard_1099"] == 750000.0


class TestScenarioService:
    def setup_method(self):
        self.service = ScenarioService()

    def test_full_stress_test(self):
        results = self.service.run_full_stress_test(
            base_revenue=Decimal("100000000"),
            base_expenses=Decimal("80000000"),
            current_aum=Decimal("10000000000"),
        )
        # Should have LNS scenarios, market scenarios, and LCM scenarios
        assert len(results) >= 6
        assert any("market" in name for name in results)
        # LCM scenarios use keys like no_carry, low_carry, moderate_carry, high_carry
        assert any("carry" in name for name in results)
