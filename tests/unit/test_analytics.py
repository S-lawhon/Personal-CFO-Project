"""Tests for analytics engines."""

from decimal import Decimal

from src.services.analytics import (
    CompensationAnalytics,
    EfficiencyAnalytics,
    LCMAnalytics,
    ProfitabilityAnalytics,
    RevenueAnalytics,
)


class TestRevenueAnalytics:
    def setup_method(self):
        self.analytics = RevenueAnalytics()

    def test_total_revenue_calculation(self):
        records = [
            {"revenue_type": "ria_advisory_fee", "gross_amount": 5000000},
            {"revenue_type": "ria_advisory_fee", "gross_amount": 3000000},
            {"revenue_type": "lcm_fee_revenue", "gross_amount": 500000},
            {"revenue_type": "lcm_carried_interest", "gross_amount": 1500000},
        ]
        result = self.analytics.calculate_total_revenue(records)
        assert result["total_revenue"] == 10000000.0
        assert result["lcm_total"] == 2000000.0
        assert result["lcm_as_pct_of_total"] == 20.0

    def test_total_revenue_excluding_lcm(self):
        records = [
            {"revenue_type": "ria_advisory_fee", "gross_amount": 8000000},
            {"revenue_type": "lcm_carried_interest", "gross_amount": 2000000},
        ]
        result = self.analytics.calculate_total_revenue(records, include_lcm=False)
        assert result["total_revenue"] == 8000000.0

    def test_revenue_by_entity(self):
        records = [
            {"entity_id": "intrua", "sub_entity_id": None, "gross_amount": 5000000},
            {"entity_id": "intrua", "sub_entity_id": "acq_1", "gross_amount": 1000000},
            {"entity_id": "lfg", "sub_entity_id": None, "gross_amount": 3000000},
        ]
        result = self.analytics.calculate_revenue_by_entity(records)
        assert result["intrua"]["total"] == 6000000.0
        assert result["intrua"]["sub_entities"]["acq_1"] == 1000000.0
        assert result["lfg"]["total"] == 3000000.0

    def test_growth_rate(self):
        result = self.analytics.calculate_growth_rate(
            Decimal("110000000"), Decimal("100000000")
        )
        assert result["growth_pct"] == 10.0


class TestProfitabilityAnalytics:
    def setup_method(self):
        self.analytics = ProfitabilityAnalytics()

    def test_entity_profitability(self):
        result = self.analytics.calculate_entity_profitability(
            revenue=Decimal("10000000"),
            advisor_compensation=Decimal("6000000"),
            operating_expenses=Decimal("2000000"),
            lns_charge_rate=Decimal("0.045"),
        )
        # LNS = 10M * 4.5% = 450K
        # Gross margin = 10M - 6M = 4M
        # Net income = 4M - 2M - 450K = 1.55M
        assert result["lns_charge"] == 450000.0
        assert result["gross_margin"] == 4000000.0
        assert result["net_income"] == 1550000.0
        assert result["compensation_ratio"] == 60.0

    def test_advisor_profitability(self):
        result = self.analytics.calculate_advisor_profitability(
            advisor_gdc=Decimal("1000000"),
            advisor_payout=Decimal("300000"),
            allocated_expenses=Decimal("50000"),
        )
        assert result["firm_gross_revenue"] == 700000.0
        assert result["firm_net_revenue"] == 650000.0


class TestLCMAnalytics:
    def setup_method(self):
        self.analytics = LCMAnalytics()

    def test_lcm_dependency_analysis(self):
        lcm_by_year = {
            2023: {"fee_revenue": 500000, "carried_interest": 0},
            2024: {"fee_revenue": 600000, "carried_interest": 3000000},
            2025: {"fee_revenue": 650000, "carried_interest": 0},
        }
        total_by_year = {
            2023: Decimal("100000000"),
            2024: Decimal("105000000"),
            2025: Decimal("110000000"),
        }
        result = self.analytics.analyze_lcm_dependency(lcm_by_year, total_by_year)
        assert result["years_with_carry"] == 1
        assert result["total_years"] == 3

    def test_carry_impact_scenarios(self):
        result = self.analytics.calculate_carry_impact_scenarios(
            base_revenue=Decimal("100000000"),
            base_expenses=Decimal("80000000"),
        )
        assert "no_carry" in result
        assert "high_carry_5pct" in result
        assert result["no_carry"]["carried_interest"] == 0.0
        assert result["high_carry_5pct"]["carried_interest"] == 5000000.0


class TestEfficiencyAnalytics:
    def setup_method(self):
        self.analytics = EfficiencyAnalytics()

    def test_efficiency_metrics(self):
        result = self.analytics.calculate_efficiency_metrics(
            total_revenue=Decimal("100000000"),
            total_aum=Decimal("10000000000"),
            advisor_count=50,
            employee_count=100,
            client_count=5000,
            lns_charges=Decimal("4500000"),
        )
        assert result["revenue_per_advisor"] == 2000000.0
        assert result["aum_per_advisor"] == 200000000.0
        assert result["clients_per_advisor"] == 100.0
        assert result["lns_as_pct_of_revenue"] == 4.5
