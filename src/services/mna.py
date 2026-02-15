"""M&A tools and valuation models for RIA acquisitions.

Includes:
- Revenue and EBITDA multiple valuations
- Book of business valuation
- Advisor retention risk adjustment
- Integration cost modeling
- Post-acquisition performance tracking
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


@dataclass
class ValuationResult:
    """Result from a valuation calculation."""

    methodology: str
    basis_amount: float
    multiple: float
    implied_value: float
    adjustments: dict = field(default_factory=dict)
    adjusted_value: float = 0.0
    assumptions: list[str] = field(default_factory=list)


@dataclass
class IntegrationModel:
    """Financial model for post-acquisition integration."""

    target_name: str
    purchase_price: float
    integration_costs: dict
    year_1_projections: dict
    year_3_projections: dict
    roi_analysis: dict
    synergies: dict


class RIAValuationEngine:
    """Valuation models specific to RIA acquisitions."""

    # Industry standard RIA multiples
    REVENUE_MULTIPLE_RANGE = (1.5, 3.5)
    EBITDA_MULTIPLE_RANGE = (6.0, 12.0)

    def revenue_multiple_valuation(
        self,
        annual_revenue: Decimal,
        multiple: Decimal,
        recurring_revenue_pct: Decimal = Decimal("0.90"),
        organic_growth_rate: Decimal = Decimal("0.05"),
    ) -> ValuationResult:
        """Value target using revenue multiple methodology."""
        implied = (annual_revenue * multiple).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        # Adjust for quality of revenue
        quality_adj = Decimal("1.0")
        if recurring_revenue_pct > Decimal("0.95"):
            quality_adj = Decimal("1.05")
        elif recurring_revenue_pct < Decimal("0.80"):
            quality_adj = Decimal("0.90")

        adjusted = (implied * quality_adj).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return ValuationResult(
            methodology="revenue_multiple",
            basis_amount=float(annual_revenue),
            multiple=float(multiple),
            implied_value=float(implied),
            adjustments={
                "recurring_revenue_pct": float(recurring_revenue_pct),
                "quality_adjustment": float(quality_adj),
                "organic_growth_rate": float(organic_growth_rate),
            },
            adjusted_value=float(adjusted),
            assumptions=[
                f"Revenue multiple of {float(multiple)}x",
                f"Recurring revenue at {float(recurring_revenue_pct)*100:.0f}%",
                f"Organic growth of {float(organic_growth_rate)*100:.0f}%",
            ],
        )

    def ebitda_multiple_valuation(
        self,
        ebitda: Decimal,
        multiple: Decimal,
        margin_adjustment: Decimal = Decimal("1.0"),
    ) -> ValuationResult:
        """Value target using EBITDA multiple methodology."""
        implied = (ebitda * multiple).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        adjusted = (implied * margin_adjustment).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        return ValuationResult(
            methodology="ebitda_multiple",
            basis_amount=float(ebitda),
            multiple=float(multiple),
            implied_value=float(implied),
            adjustments={"margin_adjustment": float(margin_adjustment)},
            adjusted_value=float(adjusted),
            assumptions=[
                f"EBITDA multiple of {float(multiple)}x",
                "EBITDA normalized for owner compensation",
            ],
        )

    def book_of_business_valuation(
        self,
        total_aum: Decimal,
        fee_rate: Decimal = Decimal("0.01"),
        retention_rate: Decimal = Decimal("0.95"),
        discount_rate: Decimal = Decimal("0.10"),
        projection_years: int = 10,
    ) -> ValuationResult:
        """
        Value based on discounted cash flows from the book of business.
        Projects fee revenue with retention decay and discounts.
        """
        annual_fees = total_aum * fee_rate
        npv = Decimal("0")
        current_aum = total_aum

        yearly_projections = []
        for year in range(1, projection_years + 1):
            current_aum = current_aum * retention_rate
            fees = current_aum * fee_rate
            discount_factor = Decimal("1") / (1 + discount_rate) ** year
            pv = fees * discount_factor
            npv += pv
            yearly_projections.append({
                "year": year,
                "aum": float(current_aum),
                "fees": float(fees),
                "pv": float(pv),
            })

        return ValuationResult(
            methodology="book_of_business",
            basis_amount=float(total_aum),
            multiple=float(npv / annual_fees) if annual_fees > 0 else 0.0,
            implied_value=float(npv),
            adjustments={
                "retention_rate": float(retention_rate),
                "discount_rate": float(discount_rate),
                "yearly_projections": yearly_projections,
            },
            adjusted_value=float(npv),
            assumptions=[
                f"Fee rate of {float(fee_rate)*100:.2f}%",
                f"Client retention of {float(retention_rate)*100:.0f}% annually",
                f"Discount rate of {float(discount_rate)*100:.0f}%",
                f"{projection_years} year projection period",
            ],
        )

    def apply_risk_adjustments(
        self,
        base_value: Decimal,
        advisor_retention_risk: Decimal = Decimal("0.05"),
        client_concentration_risk: Decimal = Decimal("0.03"),
        key_person_risk: Decimal = Decimal("0.05"),
        regulatory_risk: Decimal = Decimal("0.02"),
    ) -> dict:
        """Apply risk adjustments to a base valuation."""
        total_risk = (
            advisor_retention_risk
            + client_concentration_risk
            + key_person_risk
            + regulatory_risk
        )
        risk_adjustment = base_value * total_risk
        adjusted_value = base_value - risk_adjustment

        return {
            "base_value": float(base_value),
            "risk_adjustments": {
                "advisor_retention": float(base_value * advisor_retention_risk),
                "client_concentration": float(base_value * client_concentration_risk),
                "key_person": float(base_value * key_person_risk),
                "regulatory": float(base_value * regulatory_risk),
            },
            "total_risk_adjustment": float(risk_adjustment),
            "total_risk_pct": float(total_risk * 100),
            "adjusted_value": float(adjusted_value),
        }


class IntegrationModelEngine:
    """Models for post-acquisition integration planning."""

    def model_integration(
        self,
        target_name: str,
        purchase_price: Decimal,
        target_revenue: Decimal,
        target_expenses: Decimal,
        target_advisor_count: int,
        acquiring_entity: str,
        comp_structure_target: str,
        lns_rate: Decimal = Decimal("0.045"),
    ) -> IntegrationModel:
        """Build comprehensive integration financial model."""
        # Integration costs
        technology_costs = target_revenue * Decimal("0.02")
        legal_compliance = Decimal("50000")
        advisor_transition = Decimal("25000") * target_advisor_count
        total_integration = technology_costs + legal_compliance + advisor_transition

        # Year 1 projections (assume some revenue attrition)
        y1_retention = Decimal("0.92")
        y1_revenue = target_revenue * y1_retention
        y1_lns = y1_revenue * lns_rate

        # Determine new payout rate based on target structure
        payout_rates = {
            "intrua_w2": Decimal("0.20"),
            "intrua_1099_tiered": Decimal("0.77"),
            "lfg_w2": Decimal("0.50"),  # 30% + 20% expense
            "lfg_1099": Decimal("0.75"),
        }
        new_payout_rate = payout_rates.get(comp_structure_target, Decimal("0.50"))
        y1_comp = y1_revenue * new_payout_rate
        y1_operating = target_expenses * Decimal("0.90")  # 10% cost savings
        y1_net = y1_revenue - y1_comp - y1_operating - y1_lns

        # Year 3 projections (full integration)
        y3_growth = Decimal("1.05")  # 5% annual growth
        y3_revenue = target_revenue * y3_growth ** 3
        y3_lns = y3_revenue * lns_rate
        y3_comp = y3_revenue * new_payout_rate
        y3_operating = target_expenses * Decimal("0.80")  # 20% cost savings
        y3_net = y3_revenue - y3_comp - y3_operating - y3_lns

        # ROI
        total_investment = purchase_price + total_integration
        y1_roi = (y1_net / total_investment * 100) if total_investment > 0 else Decimal("0")

        # Synergies
        lns_platform_value = y1_revenue * Decimal("0.02")
        cross_sell = y1_revenue * Decimal("0.03")

        return IntegrationModel(
            target_name=target_name,
            purchase_price=float(purchase_price),
            integration_costs={
                "technology": float(technology_costs),
                "legal_compliance": float(legal_compliance),
                "advisor_transition": float(advisor_transition),
                "total": float(total_integration),
            },
            year_1_projections={
                "revenue": float(y1_revenue),
                "retention_rate": float(y1_retention),
                "compensation": float(y1_comp),
                "operating_expenses": float(y1_operating),
                "lns_charge": float(y1_lns),
                "net_income": float(y1_net),
            },
            year_3_projections={
                "revenue": float(y3_revenue),
                "compensation": float(y3_comp),
                "operating_expenses": float(y3_operating),
                "lns_charge": float(y3_lns),
                "net_income": float(y3_net),
            },
            roi_analysis={
                "total_investment": float(total_investment),
                "year_1_roi_pct": float(y1_roi),
                "payback_period_years": float(
                    total_investment / y1_net if y1_net > 0 else 99
                ),
            },
            synergies={
                "platform_leverage": float(lns_platform_value),
                "cross_sell_opportunity": float(cross_sell),
                "cost_savings_year_1": float(target_expenses * Decimal("0.10")),
                "cost_savings_year_3": float(target_expenses * Decimal("0.20")),
            },
        )

    def model_earnout(
        self,
        base_price: Decimal,
        earnout_total: Decimal,
        revenue_targets: list[dict],
    ) -> dict:
        """Model earnout payment schedule based on revenue targets."""
        payments = []
        for target in revenue_targets:
            year = target["year"]
            target_revenue = Decimal(str(target["target_revenue"]))
            payment_amount = Decimal(str(target["payment_amount"]))
            probability = Decimal(str(target.get("probability", 0.70)))

            payments.append({
                "year": year,
                "target_revenue": float(target_revenue),
                "payment_amount": float(payment_amount),
                "probability": float(probability),
                "expected_payment": float(payment_amount * probability),
            })

        total_expected = sum(p["expected_payment"] for p in payments)
        return {
            "base_price": float(base_price),
            "earnout_total": float(earnout_total),
            "total_deal_value": float(base_price + earnout_total),
            "expected_earnout": total_expected,
            "expected_total_cost": float(base_price) + total_expected,
            "payment_schedule": payments,
        }


class MnAService:
    """Unified M&A service combining valuation and integration tools."""

    def __init__(self) -> None:
        self.valuation = RIAValuationEngine()
        self.integration = IntegrationModelEngine()

    def comprehensive_valuation(
        self,
        annual_revenue: Decimal,
        ebitda: Decimal,
        total_aum: Decimal,
        revenue_multiple: Decimal = Decimal("2.5"),
        ebitda_multiple: Decimal = Decimal("8.0"),
    ) -> dict[str, ValuationResult]:
        """Run all valuation methodologies and provide range."""
        results = {
            "revenue_multiple": self.valuation.revenue_multiple_valuation(
                annual_revenue, revenue_multiple
            ),
            "ebitda_multiple": self.valuation.ebitda_multiple_valuation(
                ebitda, ebitda_multiple
            ),
            "book_of_business": self.valuation.book_of_business_valuation(total_aum),
        }

        values = [r.adjusted_value for r in results.values()]
        results["summary"] = ValuationResult(
            methodology="composite",
            basis_amount=float(annual_revenue),
            multiple=0.0,
            implied_value=sum(values) / len(values) if values else 0.0,
            adjustments={
                "min_value": min(values) if values else 0.0,
                "max_value": max(values) if values else 0.0,
                "avg_value": sum(values) / len(values) if values else 0.0,
            },
            adjusted_value=sum(values) / len(values) if values else 0.0,
        )
        return results
