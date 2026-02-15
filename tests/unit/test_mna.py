"""Tests for M&A valuation and integration models."""

from decimal import Decimal

from src.services.mna import IntegrationModelEngine, MnAService, RIAValuationEngine


class TestRIAValuationEngine:
    def setup_method(self):
        self.engine = RIAValuationEngine()

    def test_revenue_multiple_valuation(self):
        result = self.engine.revenue_multiple_valuation(
            annual_revenue=Decimal("10000000"),
            multiple=Decimal("2.5"),
        )
        assert result.implied_value == 25000000.0
        assert result.methodology == "revenue_multiple"

    def test_ebitda_multiple_valuation(self):
        result = self.engine.ebitda_multiple_valuation(
            ebitda=Decimal("3000000"),
            multiple=Decimal("8.0"),
        )
        assert result.implied_value == 24000000.0

    def test_book_of_business_valuation(self):
        result = self.engine.book_of_business_valuation(
            total_aum=Decimal("1000000000"),
            fee_rate=Decimal("0.01"),
        )
        assert result.implied_value > 0
        assert len(result.adjustments.get("yearly_projections", [])) == 10

    def test_risk_adjustments(self):
        result = self.engine.apply_risk_adjustments(
            base_value=Decimal("25000000"),
        )
        # Total risk = 5% + 3% + 5% + 2% = 15%
        assert result["total_risk_pct"] == 15.0
        assert result["adjusted_value"] == 21250000.0


class TestIntegrationModelEngine:
    def setup_method(self):
        self.engine = IntegrationModelEngine()

    def test_integration_model(self):
        result = self.engine.model_integration(
            target_name="Test RIA",
            purchase_price=Decimal("20000000"),
            target_revenue=Decimal("10000000"),
            target_expenses=Decimal("4000000"),
            target_advisor_count=5,
            acquiring_entity="intrua",
            comp_structure_target="intrua_w2",
        )
        assert result.target_name == "Test RIA"
        assert result.purchase_price == 20000000.0
        assert result.integration_costs["total"] > 0
        assert result.year_1_projections["revenue"] > 0
        assert result.roi_analysis["total_investment"] > 20000000.0

    def test_earnout_model(self):
        result = self.engine.model_earnout(
            base_price=Decimal("15000000"),
            earnout_total=Decimal("5000000"),
            revenue_targets=[
                {"year": 1, "target_revenue": 10000000, "payment_amount": 2500000, "probability": 0.80},
                {"year": 2, "target_revenue": 11000000, "payment_amount": 2500000, "probability": 0.60},
            ],
        )
        assert result["base_price"] == 15000000.0
        assert result["total_deal_value"] == 20000000.0
        assert len(result["payment_schedule"]) == 2
        # Expected: 2500000 * 0.80 + 2500000 * 0.60 = 3500000
        assert result["expected_earnout"] == 3500000.0


class TestMnAService:
    def setup_method(self):
        self.service = MnAService()

    def test_comprehensive_valuation(self):
        results = self.service.comprehensive_valuation(
            annual_revenue=Decimal("10000000"),
            ebitda=Decimal("3000000"),
            total_aum=Decimal("1000000000"),
        )
        assert "revenue_multiple" in results
        assert "ebitda_multiple" in results
        assert "book_of_business" in results
        assert "summary" in results
        assert results["summary"].adjusted_value > 0
