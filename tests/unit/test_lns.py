"""Tests for LNS charge calculations."""

from decimal import Decimal

from src.utils.lns import calculate_lns_charge, calculate_lns_impact


class TestLNSCalculations:
    def test_standard_charge(self):
        charge = calculate_lns_charge(Decimal("10000000"), Decimal("0.045"))
        assert charge == Decimal("450000.00")

    def test_charge_with_default_rate(self):
        charge = calculate_lns_charge(Decimal("50000000"))
        assert charge == Decimal("2250000.00")

    def test_impact_without_proposed(self):
        result = calculate_lns_impact(Decimal("100000000"))
        assert result["current_charge"] == 4500000.0
        assert "proposed_rate" not in result

    def test_impact_with_proposed(self):
        result = calculate_lns_impact(
            Decimal("100000000"),
            proposed_rate=Decimal("0.050"),
        )
        assert result["current_charge"] == 4500000.0
        assert result["proposed_charge"] == 5000000.0
        assert result["change"] == 500000.0
