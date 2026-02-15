"""Tests for all compensation calculation engines."""

from decimal import Decimal

from src.services.compensation import (
    CompensationService,
    CorporateLeadEngine,
    Intrua1099Engine,
    IntuaW2Engine,
    LFG1099Engine,
    LFGW2Engine,
)


class TestIntuaW2Engine:
    """Tests for Intrua W2 compensation: base salary + quarterly true-up to 20% GDC."""

    def setup_method(self):
        self.engine = IntuaW2Engine()

    def test_quarterly_trueup_on_track(self):
        """When on track for growth, true-up should be (YTD GDC * 20%) - salary - prior."""
        result = self.engine.calculate_quarterly_trueup(
            base_salary=Decimal("100000"),
            ytd_gdc=Decimal("500000"),
            ytd_salary_paid=Decimal("50000"),
            prior_trueups=Decimal("10000"),
            target_gdc_growth_pct=Decimal("0.10"),
            prior_year_gdc=Decimal("900000"),
        )
        # YTD target comp = 500000 * 0.20 = 100000
        # True-up = 100000 - 50000 - 10000 = 40000
        assert result.net_payout == Decimal("40000.00")
        assert result.payout_rate == Decimal("0.20")
        assert result.deductions == Decimal("0")  # No expenses for Intrua W2

    def test_quarterly_trueup_negative_capped_at_zero(self):
        """True-up should never be negative."""
        result = self.engine.calculate_quarterly_trueup(
            base_salary=Decimal("150000"),
            ytd_gdc=Decimal("200000"),
            ytd_salary_paid=Decimal("75000"),
            prior_trueups=Decimal("0"),
            target_gdc_growth_pct=Decimal("0.10"),
            prior_year_gdc=Decimal("900000"),
        )
        # YTD target comp = 200000 * 0.20 = 40000
        # True-up = 40000 - 75000 - 0 = -35000 -> capped at 0
        assert result.net_payout == Decimal("0")

    def test_growth_target_status_on_track(self):
        status = self.engine.calculate_growth_target_status(
            ytd_gdc=Decimal("600000"),
            months_elapsed=6,
            prior_year_gdc=Decimal("1000000"),
            target_growth_pct=Decimal("0.10"),
        )
        # Annualized = 600000/6 * 12 = 1200000, target = 1100000
        assert status["is_on_track"] is True
        assert status["annualized_gdc"] == 1200000.0

    def test_growth_target_status_behind(self):
        status = self.engine.calculate_growth_target_status(
            ytd_gdc=Decimal("400000"),
            months_elapsed=6,
            prior_year_gdc=Decimal("1000000"),
            target_growth_pct=Decimal("0.10"),
        )
        # Annualized = 400000/6 * 12 = 800000, target = 1100000
        assert status["is_on_track"] is False


class TestIntrua1099Engine:
    """Tests for Intrua 1099 compensation: legacy and tiered structures."""

    def setup_method(self):
        self.engine = Intrua1099Engine()

    def test_legacy_payout(self):
        result = self.engine.calculate_legacy_payout(
            gdc=Decimal("1500000"),
            negotiated_rate=Decimal("0.85"),
        )
        assert result.net_payout == Decimal("1275000.00")
        assert result.firm_revenue == Decimal("225000.00")
        assert result.details["structure"] == "legacy"

    def test_tiered_tier1_below_1m(self):
        result = self.engine.calculate_tiered_payout(
            annual_gdc=Decimal("800000"),
            period_gdc=Decimal("66666.67"),
        )
        assert result.payout_rate == Decimal("0.75")
        assert result.details["tier"] == 1

    def test_tiered_tier2_1m_to_2m(self):
        result = self.engine.calculate_tiered_payout(
            annual_gdc=Decimal("1500000"),
            period_gdc=Decimal("125000"),
        )
        assert result.payout_rate == Decimal("0.80")
        assert result.details["tier"] == 2

    def test_tiered_tier3_above_2m(self):
        result = self.engine.calculate_tiered_payout(
            annual_gdc=Decimal("2500000"),
            period_gdc=Decimal("208333.33"),
            tier_3_rate=Decimal("0.82"),
        )
        assert result.payout_rate == Decimal("0.82")
        assert result.details["tier"] == 3

    def test_project_annual_tier(self):
        projection = self.engine.project_annual_tier(
            ytd_gdc=Decimal("750000"),
            months_elapsed=6,
        )
        # Annualized = 1500000 -> Tier 2
        assert projection["projected_tier"] == 2
        assert projection["projected_rate"] == 0.80


class TestLFGW2Engine:
    """Tests for LFG W2 compensation: 30% production + 20% expense budget."""

    def setup_method(self):
        self.engine = LFGW2Engine()

    def test_production_payout(self):
        result = self.engine.calculate_payout(
            period_production=Decimal("100000"),
        )
        assert result.net_payout == Decimal("30000.00")
        assert result.payout_rate == Decimal("0.30")

    def test_expense_budget_within_limits(self):
        budget = self.engine.calculate_expense_budget(
            ytd_production=Decimal("1100000"),
            annual_production_budget=Decimal("1200000"),
            ytd_expenses=Decimal("100000"),
        )
        assert budget["annual_expense_budget"] == 240000.0
        # 1100000 > 1200000 * 0.90 = 1080000 -> not below trigger
        assert budget["production_below_trigger"] is False
        assert budget["alert_payout_cut_triggered"] is False

    def test_expense_budget_trigger_payout_cut(self):
        """If production falls below 90% of budget, trigger payout cut."""
        budget = self.engine.calculate_expense_budget(
            ytd_production=Decimal("500000"),
            annual_production_budget=Decimal("1200000"),
        )
        # 500000 < 1200000 * 0.90 = 1080000
        assert budget["production_below_trigger"] is True
        assert budget["alert_payout_cut_triggered"] is True

    def test_expense_approaching_limit_alert(self):
        budget = self.engine.calculate_expense_budget(
            ytd_production=Decimal("1000000"),
            annual_production_budget=Decimal("1200000"),
            ytd_expenses=Decimal("200000"),
        )
        # 200000 / 240000 = 83.3% -> alert triggered
        assert budget["alert_expense_approaching_limit"] is True


class TestLFG1099Engine:
    """Tests for LFG 1099 compensation: 75% minus staff costs."""

    def setup_method(self):
        self.engine = LFG1099Engine()

    def test_payout_with_staff_costs(self):
        result = self.engine.calculate_payout(
            period_gdc=Decimal("100000"),
            period_staff_costs=Decimal("15000"),
        )
        # Gross payout = 100000 * 0.75 = 75000
        # Net payout = 75000 - 15000 = 60000
        assert result.gross_payout == Decimal("75000.00")
        assert result.deductions == Decimal("15000")
        assert result.net_payout == Decimal("60000.00")

    def test_payout_staff_costs_exceed_gross(self):
        """If staff costs exceed gross payout, net should be 0."""
        result = self.engine.calculate_payout(
            period_gdc=Decimal("50000"),
            period_staff_costs=Decimal("40000"),
        )
        # Gross = 37500, net = 37500 - 40000 = -2500 -> 0
        assert result.net_payout == Decimal("0")

    def test_calculate_staff_costs(self):
        costs = self.engine.calculate_staff_costs([
            {"staff_name": "Jane Doe", "staff_role": "financial_planner",
             "annual_cost": 80000, "allocation_pct": 1.0},
            {"staff_name": "John Smith", "staff_role": "csa",
             "annual_cost": 55000, "allocation_pct": 0.5},
        ])
        assert costs["total_annual_cost"] == 107500.0
        assert costs["staff_count"] == 2
        assert costs["monthly_cost"] == 8958.33


class TestCorporateLeadEngine:
    """Tests for Corporate Leads: 50% payout, LASI owns clients."""

    def setup_method(self):
        self.engine = CorporateLeadEngine()

    def test_standard_payout(self):
        result = self.engine.calculate_payout(
            period_revenue=Decimal("200000"),
        )
        assert result.net_payout == Decimal("100000.00")
        assert result.payout_rate == Decimal("0.50")
        assert result.details["client_ownership"] == "lasi"

    def test_profitability_comparison(self):
        comparison = self.engine.compare_profitability(
            revenue=Decimal("1000000"),
        )
        # Corporate lead firm revenue = 500000
        # Standard 1099 firm revenue = 250000
        assert comparison["corporate_lead_firm_revenue"] == 500000.0
        assert comparison["standard_1099_firm_revenue"] == 250000.0
        assert comparison["additional_firm_revenue"] == 250000.0


class TestCompensationService:
    """Tests for the unified compensation service router."""

    def setup_method(self):
        self.service = CompensationService()

    def test_route_to_lfg_w2(self):
        result = self.service.calculate_advisor_compensation(
            structure="lfg_w2",
            period_production=Decimal("100000"),
        )
        assert result.payout_rate == Decimal("0.30")

    def test_route_to_corporate_lead(self):
        result = self.service.calculate_advisor_compensation(
            structure="lfg_corporate_lead",
            period_revenue=Decimal("200000"),
        )
        assert result.payout_rate == Decimal("0.50")

    def test_invalid_structure_raises(self):
        try:
            self.service.calculate_advisor_compensation(
                structure="invalid_structure",
            )
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Unknown compensation structure" in str(e)
