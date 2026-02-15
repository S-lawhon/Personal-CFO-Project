"""Scenario analysis and stress testing for LASI division.

Scenarios include:
- Compensation structure changes
- LNS rate sensitivity
- LCM revenue scenarios
- Market impact (AUM decline)
- Advisor changes
- Acquisition integration
"""

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


@dataclass
class ScenarioResult:
    """Result from a scenario analysis."""

    scenario_name: str
    description: str
    base_case: dict
    scenario_case: dict
    impact: dict
    assumptions: list[str] = field(default_factory=list)


class CompensationScenarios:
    """Compensation structure change scenarios."""

    def model_1099_to_tiered_migration(
        self,
        legacy_advisors: list[dict],
    ) -> ScenarioResult:
        """
        Model impact of migrating all Intrua legacy 1099 to new tiered structure.
        Each advisor dict: {gdc, current_rate, name}
        """
        base_total_payout = Decimal("0")
        new_total_payout = Decimal("0")
        advisor_impacts = []

        for advisor in legacy_advisors:
            gdc = Decimal(str(advisor["gdc"]))
            current_rate = Decimal(str(advisor["current_rate"]))
            base_payout = gdc * current_rate

            # Determine new tier
            if gdc < Decimal("1000000"):
                new_rate = Decimal("0.75")
                tier = 1
            elif gdc < Decimal("2000000"):
                new_rate = Decimal("0.80")
                tier = 2
            else:
                new_rate = Decimal("0.80")
                tier = 3

            new_payout = gdc * new_rate
            base_total_payout += base_payout
            new_total_payout += new_payout

            advisor_impacts.append({
                "name": advisor.get("name", "Unknown"),
                "gdc": float(gdc),
                "current_rate": float(current_rate),
                "new_rate": float(new_rate),
                "new_tier": tier,
                "current_payout": float(base_payout),
                "new_payout": float(new_payout),
                "change": float(new_payout - base_payout),
            })

        total_gdc = sum(Decimal(str(a["gdc"])) for a in legacy_advisors)

        return ScenarioResult(
            scenario_name="intrua_1099_migration",
            description="Impact of migrating all legacy 1099 advisors to new tiered structure",
            base_case={
                "total_gdc": float(total_gdc),
                "total_payout": float(base_total_payout),
                "firm_revenue": float(total_gdc - base_total_payout),
            },
            scenario_case={
                "total_gdc": float(total_gdc),
                "total_payout": float(new_total_payout),
                "firm_revenue": float(total_gdc - new_total_payout),
            },
            impact={
                "payout_change": float(new_total_payout - base_total_payout),
                "firm_revenue_change": float(base_total_payout - new_total_payout),
                "advisor_count": len(legacy_advisors),
                "advisor_impacts": advisor_impacts,
            },
            assumptions=[
                "All advisors migrate simultaneously",
                "GDC remains unchanged during transition",
                "Tier 3 (>$2M) uses 80% as placeholder rate",
            ],
        )

    def model_1099_to_w2_conversion(
        self,
        advisor_gdc: Decimal,
        current_1099_rate: Decimal,
        proposed_w2_salary: Decimal,
        proposed_w2_rate: Decimal,
        estimated_benefits_cost: Decimal,
    ) -> ScenarioResult:
        """Model converting a 1099 advisor to W2 status."""
        current_payout = advisor_gdc * current_1099_rate
        new_comp = max(proposed_w2_salary, advisor_gdc * proposed_w2_rate) + estimated_benefits_cost

        return ScenarioResult(
            scenario_name="1099_to_w2_conversion",
            description="Financial impact of converting 1099 advisor to W2",
            base_case={
                "gdc": float(advisor_gdc),
                "payout_rate": float(current_1099_rate),
                "total_cost": float(current_payout),
                "firm_revenue": float(advisor_gdc - current_payout),
            },
            scenario_case={
                "gdc": float(advisor_gdc),
                "salary": float(proposed_w2_salary),
                "target_rate": float(proposed_w2_rate),
                "benefits_cost": float(estimated_benefits_cost),
                "total_cost": float(new_comp),
                "firm_revenue": float(advisor_gdc - new_comp),
            },
            impact={
                "cost_change": float(new_comp - current_payout),
                "firm_revenue_change": float(current_payout - new_comp),
            },
            assumptions=[
                "GDC remains unchanged after conversion",
                "Benefits cost is estimated annual total",
            ],
        )

    def model_corporate_leads_expansion(
        self,
        current_corporate_leads_revenue: Decimal,
        projected_new_revenue: Decimal,
        corporate_rate: Decimal = Decimal("0.50"),
        standard_rate: Decimal = Decimal("0.75"),
    ) -> ScenarioResult:
        """Model expansion of corporate leads program."""
        current_payout = current_corporate_leads_revenue * corporate_rate
        new_total_revenue = current_corporate_leads_revenue + projected_new_revenue
        new_total_payout = new_total_revenue * corporate_rate
        # Compare to if this revenue came through standard 1099
        alt_payout = projected_new_revenue * standard_rate

        return ScenarioResult(
            scenario_name="corporate_leads_expansion",
            description="Profitability impact of expanding Schwab Advisor Network leads",
            base_case={
                "revenue": float(current_corporate_leads_revenue),
                "payout": float(current_payout),
                "firm_revenue": float(current_corporate_leads_revenue - current_payout),
            },
            scenario_case={
                "total_revenue": float(new_total_revenue),
                "new_revenue": float(projected_new_revenue),
                "total_payout": float(new_total_payout),
                "firm_revenue": float(new_total_revenue - new_total_payout),
            },
            impact={
                "incremental_revenue": float(projected_new_revenue),
                "incremental_payout": float(projected_new_revenue * corporate_rate),
                "incremental_firm_revenue": float(projected_new_revenue * (1 - corporate_rate)),
                "savings_vs_standard_1099": float(alt_payout - projected_new_revenue * corporate_rate),
            },
            assumptions=[
                "LASI retains client ownership",
                "50% payout rate maintained",
            ],
        )


class LNSScenarios:
    """LNS rate change sensitivity analysis."""

    def model_rate_change(
        self,
        current_revenue: Decimal,
        current_rate: Decimal = Decimal("0.045"),
        proposed_rate: Decimal = Decimal("0.050"),
    ) -> ScenarioResult:
        """Model impact of LNS rate change on LASI profitability."""
        current_charge = current_revenue * current_rate
        proposed_charge = current_revenue * proposed_rate

        return ScenarioResult(
            scenario_name="lns_rate_change",
            description=f"Impact of LNS rate change from {float(current_rate)*100:.1f}% to {float(proposed_rate)*100:.1f}%",
            base_case={
                "revenue": float(current_revenue),
                "lns_rate": float(current_rate),
                "lns_charge": float(current_charge),
            },
            scenario_case={
                "revenue": float(current_revenue),
                "lns_rate": float(proposed_rate),
                "lns_charge": float(proposed_charge),
            },
            impact={
                "additional_charge": float(proposed_charge - current_charge),
                "rate_change_bps": float((proposed_rate - current_rate) * 10000),
            },
            assumptions=[
                "Revenue remains constant",
                "Rate change applies to all LASI entities equally",
            ],
        )

    def calculate_breakeven_rate(
        self,
        revenue: Decimal,
        current_expenses: Decimal,
        target_net_income: Decimal,
    ) -> dict:
        """Calculate the maximum LNS rate that maintains target profitability."""
        available_for_lns = revenue - current_expenses - target_net_income
        if revenue > 0:
            breakeven_rate = available_for_lns / revenue
        else:
            breakeven_rate = Decimal("0")
        return {
            "revenue": float(revenue),
            "current_expenses_ex_lns": float(current_expenses),
            "target_net_income": float(target_net_income),
            "max_lns_charge": float(available_for_lns),
            "breakeven_rate": float(breakeven_rate),
            "breakeven_rate_pct": float(breakeven_rate * 100),
        }


class MarketScenarios:
    """Market impact stress testing."""

    def model_aum_decline(
        self,
        current_aum: Decimal,
        current_revenue: Decimal,
        decline_pct: Decimal,
        revenue_to_aum_ratio: Decimal | None = None,
    ) -> ScenarioResult:
        """Model impact of market-driven AUM decline on revenue."""
        if revenue_to_aum_ratio is None:
            revenue_to_aum_ratio = (
                current_revenue / current_aum if current_aum > 0 else Decimal("0.01")
            )

        new_aum = current_aum * (1 - decline_pct)
        new_revenue = new_aum * revenue_to_aum_ratio

        return ScenarioResult(
            scenario_name=f"market_decline_{int(decline_pct*100)}pct",
            description=f"Impact of {int(decline_pct*100)}% AUM decline",
            base_case={
                "aum": float(current_aum),
                "revenue": float(current_revenue),
            },
            scenario_case={
                "aum": float(new_aum),
                "revenue": float(new_revenue),
            },
            impact={
                "aum_decline": float(current_aum - new_aum),
                "revenue_decline": float(current_revenue - new_revenue),
                "revenue_decline_pct": float(
                    ((current_revenue - new_revenue) / current_revenue * 100)
                    if current_revenue > 0 else 0
                ),
            },
            assumptions=[
                f"AUM declines by {int(decline_pct*100)}%",
                f"Revenue-to-AUM ratio of {float(revenue_to_aum_ratio)*100:.2f}% maintained",
                "No client departures modeled",
            ],
        )

    def model_advisor_departure(
        self,
        advisor_gdc: Decimal,
        advisor_payout: Decimal,
        client_retention_pct: Decimal = Decimal("0.70"),
        replacement_timeline_months: int = 6,
    ) -> ScenarioResult:
        """Model impact of a top producer departure."""
        retained_revenue = advisor_gdc * client_retention_pct
        lost_revenue = advisor_gdc - retained_revenue
        saved_payout = advisor_payout
        # During replacement, firm keeps retained revenue at 0% payout
        interim_revenue = retained_revenue * replacement_timeline_months / 12

        return ScenarioResult(
            scenario_name="advisor_departure",
            description="Impact of top producer departure",
            base_case={
                "advisor_gdc": float(advisor_gdc),
                "advisor_payout": float(advisor_payout),
                "firm_net": float(advisor_gdc - advisor_payout),
            },
            scenario_case={
                "retained_revenue": float(retained_revenue),
                "lost_revenue": float(lost_revenue),
                "payout_saved": float(saved_payout),
                "interim_firm_revenue": float(interim_revenue),
            },
            impact={
                "net_revenue_loss": float(lost_revenue),
                "first_year_impact": float(lost_revenue - saved_payout),
                "client_retention_pct": float(client_retention_pct),
            },
            assumptions=[
                f"{float(client_retention_pct)*100:.0f}% client retention assumed",
                f"{replacement_timeline_months} month replacement timeline",
                "Retained clients generate same revenue per client",
            ],
        )


class LCMScenarios:
    """LCM carried interest and fee revenue scenarios."""

    def model_carried_interest_scenarios(
        self,
        base_revenue: Decimal,
        base_expenses: Decimal,
    ) -> dict[str, ScenarioResult]:
        """Generate all standard LCM carried interest scenarios."""
        scenarios = {}
        cases = {
            "no_carry": Decimal("0"),
            "low_carry": base_revenue * Decimal("0.015"),
            "moderate_carry": base_revenue * Decimal("0.03"),
            "high_carry": base_revenue * Decimal("0.05"),
        }
        base_net = base_revenue - base_expenses
        for name, carry_amount in cases.items():
            total_rev = base_revenue + carry_amount
            # LNS charge applies to total revenue including carry
            lns_on_carry = carry_amount * Decimal("0.045")
            scenario_net = total_rev - base_expenses - lns_on_carry

            scenarios[name] = ScenarioResult(
                scenario_name=f"lcm_{name}",
                description=f"LCM carried interest: {name.replace('_', ' ')}",
                base_case={
                    "revenue": float(base_revenue),
                    "net_income": float(base_net),
                },
                scenario_case={
                    "carried_interest": float(carry_amount),
                    "total_revenue": float(total_rev),
                    "additional_lns": float(lns_on_carry),
                    "net_income": float(scenario_net),
                },
                impact={
                    "revenue_uplift": float(carry_amount),
                    "net_income_uplift": float(scenario_net - base_net),
                    "carry_as_pct_of_revenue": float(
                        (carry_amount / total_rev * 100) if total_rev > 0 else 0
                    ),
                },
                assumptions=[
                    "Carried interest subject to LNS charge at 4.5%",
                    "No additional advisor payout on carried interest",
                ],
            )
        return scenarios

    def model_lcm_loss(
        self,
        current_lcm_fee_revenue: Decimal,
        current_lcm_carry: Decimal,
        base_revenue: Decimal,
    ) -> ScenarioResult:
        """Model complete loss of LCM relationship."""
        lcm_total = current_lcm_fee_revenue + current_lcm_carry
        return ScenarioResult(
            scenario_name="lcm_relationship_loss",
            description="Impact of losing LCM relationship entirely",
            base_case={
                "total_revenue": float(base_revenue),
                "lcm_fee_revenue": float(current_lcm_fee_revenue),
                "lcm_carried_interest": float(current_lcm_carry),
                "lcm_total": float(lcm_total),
            },
            scenario_case={
                "total_revenue": float(base_revenue - lcm_total),
                "lcm_revenue": 0.0,
            },
            impact={
                "revenue_loss": float(lcm_total),
                "revenue_loss_pct": float(
                    (lcm_total / base_revenue * 100) if base_revenue > 0 else 0
                ),
                "lns_savings": float(lcm_total * Decimal("0.045")),
            },
            assumptions=[
                "All LCM revenue streams lost",
                "No replacement revenue source",
                "LNS charge reduction on lost revenue",
            ],
        )


class ScenarioService:
    """Unified scenario analysis service."""

    def __init__(self) -> None:
        self.compensation = CompensationScenarios()
        self.lns = LNSScenarios()
        self.market = MarketScenarios()
        self.lcm = LCMScenarios()

    def run_full_stress_test(
        self,
        base_revenue: Decimal,
        base_expenses: Decimal,
        current_aum: Decimal,
        lns_rate: Decimal = Decimal("0.045"),
    ) -> dict[str, ScenarioResult]:
        """Run comprehensive stress test across all scenario types."""
        results = {}

        # LNS scenarios
        for rate in [Decimal("0.04"), Decimal("0.05"), Decimal("0.055")]:
            result = self.lns.model_rate_change(base_revenue, lns_rate, rate)
            results[result.scenario_name] = result

        # Market scenarios
        for decline in [Decimal("0.10"), Decimal("0.20"), Decimal("0.30")]:
            result = self.market.model_aum_decline(current_aum, base_revenue, decline)
            results[result.scenario_name] = result

        # LCM scenarios
        lcm_results = self.lcm.model_carried_interest_scenarios(base_revenue, base_expenses)
        results.update(lcm_results)

        return results
