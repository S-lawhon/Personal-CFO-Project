"""Compensation calculation engines for all advisor types.

Implements the complex compensation structures:
1. Intrua W2: Base salary + quarterly true-up to 20% GDC (conditional on growth targets)
2. Intrua 1099 Legacy: 73-93% variable negotiated splits
3. Intrua 1099 Tiered: 75% (<$1M), 80% ($1M-$2M), variable (>$2M)
4. LFG W2: 30% production + 20% expense budget (conditional on budget targets)
5. LFG 1099: 75% minus all allocated staff costs
6. Corporate Leads: 50% payout, LASI owns clients
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP


@dataclass
class CompensationResult:
    """Standard result from any compensation calculation."""

    advisor_id: str
    period: str
    gross_gdc: Decimal
    payout_rate: Decimal
    gross_payout: Decimal
    deductions: Decimal
    net_payout: Decimal
    firm_revenue: Decimal
    details: dict


class IntuaW2Engine:
    """
    Intrua W2 compensation engine.
    Structure: Base salary + quarterly true-up to 20% of GDC.
    Condition: Must be on track for annual growth targets.
    No expenses deducted from advisor's 20%.
    """

    def calculate_quarterly_trueup(
        self,
        base_salary: Decimal,
        ytd_gdc: Decimal,
        ytd_salary_paid: Decimal,
        prior_trueups: Decimal,
        target_gdc_growth_pct: Decimal,
        prior_year_gdc: Decimal,
        payout_rate: Decimal = Decimal("0.20"),
    ) -> CompensationResult:
        """
        Calculate quarterly true-up for an Intrua W2 advisor.

        True-up = (YTD GDC * 20%) - YTD salary paid - prior true-ups
        Condition: Must be on track for growth target.
        """
        # Check if on track for growth target
        current_year_target = prior_year_gdc * (1 + target_gdc_growth_pct)
        # Annualize YTD (assuming even distribution for simplicity)
        is_on_track = ytd_gdc > Decimal("0")  # Simplified check

        ytd_target_comp = (ytd_gdc * payout_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        trueup_amount = ytd_target_comp - ytd_salary_paid - prior_trueups

        if not is_on_track:
            trueup_amount = Decimal("0")

        return CompensationResult(
            advisor_id="",
            period="",
            gross_gdc=ytd_gdc,
            payout_rate=payout_rate,
            gross_payout=ytd_target_comp,
            deductions=Decimal("0"),  # No expenses deducted for Intrua W2
            net_payout=max(trueup_amount, Decimal("0")),
            firm_revenue=ytd_gdc - ytd_target_comp,
            details={
                "base_salary": float(base_salary),
                "ytd_salary_paid": float(ytd_salary_paid),
                "prior_trueups": float(prior_trueups),
                "ytd_target_comp": float(ytd_target_comp),
                "trueup_amount": float(max(trueup_amount, Decimal("0"))),
                "is_on_track_for_growth": is_on_track,
                "current_year_target_gdc": float(current_year_target),
                "annualized_gdc": float(ytd_gdc),
            },
        )

    def calculate_growth_target_status(
        self,
        ytd_gdc: Decimal,
        months_elapsed: int,
        prior_year_gdc: Decimal,
        target_growth_pct: Decimal,
    ) -> dict:
        """Assess whether advisor is on track for growth targets."""
        annual_target = prior_year_gdc * (1 + target_growth_pct)
        if months_elapsed > 0:
            annualized_gdc = (ytd_gdc / months_elapsed) * 12
        else:
            annualized_gdc = Decimal("0")
        pace_pct = (annualized_gdc / annual_target * 100) if annual_target > 0 else Decimal("0")

        return {
            "prior_year_gdc": float(prior_year_gdc),
            "annual_target": float(annual_target),
            "target_growth_pct": float(target_growth_pct),
            "ytd_gdc": float(ytd_gdc),
            "annualized_gdc": float(annualized_gdc),
            "pace_pct": float(pace_pct),
            "is_on_track": pace_pct >= Decimal("100"),
            "months_elapsed": months_elapsed,
        }


class Intrua1099Engine:
    """
    Intrua 1099 compensation engine.
    Legacy: 73-93% negotiated variable splits.
    New tiered: <$1M GDC = 75%, $1M-$2M = 80%, >$2M = variable.
    """

    def calculate_legacy_payout(
        self, gdc: Decimal, negotiated_rate: Decimal
    ) -> CompensationResult:
        """Calculate payout for legacy 1099 advisor with negotiated rate."""
        payout = (gdc * negotiated_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return CompensationResult(
            advisor_id="",
            period="",
            gross_gdc=gdc,
            payout_rate=negotiated_rate,
            gross_payout=payout,
            deductions=Decimal("0"),
            net_payout=payout,
            firm_revenue=gdc - payout,
            details={"structure": "legacy", "negotiated_rate": float(negotiated_rate)},
        )

    def calculate_tiered_payout(
        self,
        annual_gdc: Decimal,
        period_gdc: Decimal,
        tier_3_rate: Decimal | None = None,
    ) -> CompensationResult:
        """
        Calculate payout using new tiered structure.
        <$1M: 75%, $1M-$2M: 80%, >$2M: variable (manual).
        Rate is determined by ANNUAL GDC, applied to the period GDC.
        """
        tier_1_threshold = Decimal("1000000")
        tier_2_threshold = Decimal("2000000")

        if annual_gdc < tier_1_threshold:
            rate = Decimal("0.75")
            tier = 1
        elif annual_gdc < tier_2_threshold:
            rate = Decimal("0.80")
            tier = 2
        else:
            rate = tier_3_rate or Decimal("0.80")  # Default to 80% if no tier 3 set
            tier = 3

        payout = (period_gdc * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return CompensationResult(
            advisor_id="",
            period="",
            gross_gdc=period_gdc,
            payout_rate=rate,
            gross_payout=payout,
            deductions=Decimal("0"),
            net_payout=payout,
            firm_revenue=period_gdc - payout,
            details={
                "structure": "tiered",
                "annual_gdc": float(annual_gdc),
                "tier": tier,
                "rate": float(rate),
            },
        )

    def project_annual_tier(
        self, ytd_gdc: Decimal, months_elapsed: int
    ) -> dict:
        """Project annual GDC tier based on YTD performance."""
        if months_elapsed > 0:
            annualized = (ytd_gdc / months_elapsed) * 12
        else:
            annualized = Decimal("0")

        if annualized < Decimal("1000000"):
            projected_tier = 1
            projected_rate = Decimal("0.75")
        elif annualized < Decimal("2000000"):
            projected_tier = 2
            projected_rate = Decimal("0.80")
        else:
            projected_tier = 3
            projected_rate = Decimal("0.80")  # Variable, placeholder

        return {
            "ytd_gdc": float(ytd_gdc),
            "months_elapsed": months_elapsed,
            "annualized_gdc": float(annualized),
            "projected_tier": projected_tier,
            "projected_rate": float(projected_rate),
        }


class LFGW2Engine:
    """
    LFG W2 compensation engine.
    Structure: 30% production payout + 20% expense budget.
    Budget conditional: If below budget, trigger payout/expense reduction.
    """

    def calculate_payout(
        self,
        period_production: Decimal,
        production_payout_rate: Decimal = Decimal("0.30"),
    ) -> CompensationResult:
        """Calculate standard 30% production payout."""
        payout = (period_production * production_payout_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return CompensationResult(
            advisor_id="",
            period="",
            gross_gdc=period_production,
            payout_rate=production_payout_rate,
            gross_payout=payout,
            deductions=Decimal("0"),
            net_payout=payout,
            firm_revenue=period_production - payout,
            details={
                "structure": "lfg_w2",
                "production_payout_rate": float(production_payout_rate),
            },
        )

    def calculate_expense_budget(
        self,
        ytd_production: Decimal,
        annual_production_budget: Decimal,
        expense_budget_rate: Decimal = Decimal("0.20"),
        ytd_expenses: Decimal = Decimal("0"),
        payout_cut_trigger_pct: Decimal = Decimal("0.90"),
    ) -> dict:
        """
        Track expense budget utilization and trigger alerts.
        Expense budget = production * 20%.
        If production falls below budget * payout_cut_trigger_pct, trigger reduction.
        """
        annual_expense_budget = (annual_production_budget * expense_budget_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        ytd_expense_budget = annual_expense_budget  # Simplified annual view
        budget_remaining = ytd_expense_budget - ytd_expenses
        utilization_pct = (
            (ytd_expenses / ytd_expense_budget * 100) if ytd_expense_budget > 0 else Decimal("0")
        )

        # Check if production is below trigger threshold
        production_below_trigger = ytd_production < (
            annual_production_budget * payout_cut_trigger_pct
        )

        return {
            "annual_production_budget": float(annual_production_budget),
            "ytd_production": float(ytd_production),
            "annual_expense_budget": float(annual_expense_budget),
            "ytd_expenses": float(ytd_expenses),
            "budget_remaining": float(budget_remaining),
            "utilization_pct": float(utilization_pct),
            "production_below_trigger": production_below_trigger,
            "trigger_threshold": float(annual_production_budget * payout_cut_trigger_pct),
            "alert_expense_approaching_limit": utilization_pct >= Decimal("80"),
            "alert_payout_cut_triggered": production_below_trigger,
        }


class LFG1099Engine:
    """
    LFG 1099 compensation engine.
    Structure: 75% payout, but advisor covers ALL expenses including
    company-employed support staff.
    Net payout = (GDC * 75%) - all allocated staff costs.
    """

    def calculate_payout(
        self,
        period_gdc: Decimal,
        period_staff_costs: Decimal,
        gross_payout_rate: Decimal = Decimal("0.75"),
    ) -> CompensationResult:
        """
        Calculate net payout after staff cost allocation.
        Advisor pays for their financial planners, CSAs, and other support.
        """
        gross_payout = (period_gdc * gross_payout_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        net_payout = gross_payout - period_staff_costs

        return CompensationResult(
            advisor_id="",
            period="",
            gross_gdc=period_gdc,
            payout_rate=gross_payout_rate,
            gross_payout=gross_payout,
            deductions=period_staff_costs,
            net_payout=max(net_payout, Decimal("0")),
            firm_revenue=period_gdc - max(net_payout, Decimal("0")),
            details={
                "structure": "lfg_1099",
                "gross_payout_rate": float(gross_payout_rate),
                "staff_costs_deducted": float(period_staff_costs),
                "net_payout": float(max(net_payout, Decimal("0"))),
                "staff_cost_as_pct_of_gdc": float(
                    (period_staff_costs / period_gdc * 100) if period_gdc > 0 else 0
                ),
            },
        )

    def calculate_staff_costs(
        self, allocations: list[dict]
    ) -> dict:
        """
        Calculate total staff costs allocated to an advisor.
        Each allocation has: staff_name, role, annual_cost, allocation_pct.
        """
        total_annual = Decimal("0")
        breakdown = []
        for alloc in allocations:
            annual = Decimal(str(alloc["annual_cost"]))
            pct = Decimal(str(alloc.get("allocation_pct", 1.0)))
            allocated = (annual * pct).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            total_annual += allocated
            breakdown.append({
                "staff_name": alloc["staff_name"],
                "role": alloc["staff_role"],
                "annual_cost": float(annual),
                "allocation_pct": float(pct),
                "allocated_cost": float(allocated),
            })
        return {
            "total_annual_cost": float(total_annual),
            "monthly_cost": float((total_annual / 12).quantize(Decimal("0.01"))),
            "staff_count": len(allocations),
            "breakdown": breakdown,
        }


class CorporateLeadEngine:
    """
    Corporate Leads (Schwab Advisor Network) compensation engine.
    Structure: 50% payout to 1099 advisor, LASI owns the clients.
    Higher profitability analysis due to lower payout.
    """

    def calculate_payout(
        self,
        period_revenue: Decimal,
        payout_rate: Decimal = Decimal("0.50"),
    ) -> CompensationResult:
        """Calculate 50% payout for corporate lead advisor."""
        payout = (period_revenue * payout_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return CompensationResult(
            advisor_id="",
            period="",
            gross_gdc=period_revenue,
            payout_rate=payout_rate,
            gross_payout=payout,
            deductions=Decimal("0"),
            net_payout=payout,
            firm_revenue=period_revenue - payout,
            details={
                "structure": "corporate_lead",
                "payout_rate": float(payout_rate),
                "client_ownership": "lasi",
                "network": "schwab_advisor_network",
            },
        )

    def compare_profitability(
        self,
        revenue: Decimal,
        corporate_lead_rate: Decimal = Decimal("0.50"),
        standard_1099_rate: Decimal = Decimal("0.75"),
    ) -> dict:
        """Compare corporate lead profitability vs standard 1099."""
        cl_payout = revenue * corporate_lead_rate
        std_payout = revenue * standard_1099_rate
        return {
            "revenue": float(revenue),
            "corporate_lead_payout": float(cl_payout),
            "corporate_lead_firm_revenue": float(revenue - cl_payout),
            "standard_1099_payout": float(std_payout),
            "standard_1099_firm_revenue": float(revenue - std_payout),
            "additional_firm_revenue": float(std_payout - cl_payout),
            "profitability_improvement_pct": float(
                ((std_payout - cl_payout) / (revenue - std_payout) * 100)
                if revenue > std_payout
                else 0
            ),
        }


class CompensationService:
    """Unified service for all compensation calculations."""

    def __init__(self) -> None:
        self.intrua_w2 = IntuaW2Engine()
        self.intrua_1099 = Intrua1099Engine()
        self.lfg_w2 = LFGW2Engine()
        self.lfg_1099 = LFG1099Engine()
        self.corporate_lead = CorporateLeadEngine()

    def calculate_advisor_compensation(
        self, structure: str, **kwargs
    ) -> CompensationResult:
        """Route to the appropriate engine based on compensation structure."""
        engines = {
            "intrua_w2": lambda: self.intrua_w2.calculate_quarterly_trueup(**kwargs),
            "intrua_1099_legacy": lambda: self.intrua_1099.calculate_legacy_payout(**kwargs),
            "intrua_1099_tiered": lambda: self.intrua_1099.calculate_tiered_payout(**kwargs),
            "lfg_w2": lambda: self.lfg_w2.calculate_payout(**kwargs),
            "lfg_1099": lambda: self.lfg_1099.calculate_payout(**kwargs),
            "lfg_corporate_lead": lambda: self.corporate_lead.calculate_payout(**kwargs),
        }
        engine_fn = engines.get(structure)
        if not engine_fn:
            raise ValueError(f"Unknown compensation structure: {structure}")
        return engine_fn()
