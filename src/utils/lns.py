"""LNS (Larson Network Services) charge calculation utilities.

Current year: 4.5% of gross revenue (fixed).
Rate adjusted annually based on projected LNS operating costs.
"""

from decimal import Decimal, ROUND_HALF_UP

from config.settings import settings


def calculate_lns_charge(
    gross_revenue: Decimal,
    rate: Decimal | None = None,
) -> Decimal:
    """Calculate LNS charge on gross revenue."""
    if rate is None:
        rate = Decimal(str(settings.lns_charge_rate))
    return (gross_revenue * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_lns_impact(
    gross_revenue: Decimal,
    current_rate: Decimal = Decimal("0.045"),
    proposed_rate: Decimal | None = None,
) -> dict:
    """Calculate LNS charge impact and optional rate change analysis."""
    current_charge = calculate_lns_charge(gross_revenue, current_rate)
    result = {
        "gross_revenue": float(gross_revenue),
        "current_rate": float(current_rate),
        "current_charge": float(current_charge),
    }
    if proposed_rate is not None:
        proposed_charge = calculate_lns_charge(gross_revenue, proposed_rate)
        result.update({
            "proposed_rate": float(proposed_rate),
            "proposed_charge": float(proposed_charge),
            "change": float(proposed_charge - current_charge),
        })
    return result
