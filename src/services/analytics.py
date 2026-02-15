"""Analytics engine for multi-level dashboards and metrics.

Provides analytics at all levels:
- Division (LASI Consolidated)
- RIA (Intrua & LFG separate)
- Sub-Entity (Acquisition tracking)
- Advisor level
- Investment Division
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from config.settings import settings


@dataclass
class MetricResult:
    """Standard result container for analytics metrics."""

    metric_name: str
    value: float
    period: str
    entity_id: str | None = None
    comparison_value: float | None = None
    comparison_period: str | None = None
    change_pct: float | None = None
    breakdown: dict | None = None


@dataclass
class DashboardData:
    """Container for dashboard-level data."""

    level: str
    entity_name: str
    period: str
    metrics: list[MetricResult] = field(default_factory=list)
    sub_data: list["DashboardData"] = field(default_factory=list)


class RevenueAnalytics:
    """Revenue analysis across all dimensions."""

    def calculate_total_revenue(
        self,
        revenue_records: list[dict],
        include_lcm: bool = True,
    ) -> dict:
        """Calculate total LASI revenue by type."""
        totals: dict[str, Decimal] = {}
        for record in revenue_records:
            rev_type = record.get("revenue_type", "other")
            amount = Decimal(str(record.get("gross_amount", 0)))
            totals[rev_type] = totals.get(rev_type, Decimal("0")) + amount

        total = sum(totals.values())
        lcm_total = totals.get("lcm_fee_revenue", Decimal("0")) + totals.get(
            "lcm_carried_interest", Decimal("0")
        )

        if not include_lcm:
            total -= lcm_total

        return {
            "total_revenue": float(total),
            "by_type": {k: float(v) for k, v in totals.items()},
            "lcm_total": float(lcm_total),
            "lcm_as_pct_of_total": float(
                (lcm_total / total * 100) if total > 0 else 0
            ),
            "organic_revenue": float(total - lcm_total),
        }

    def calculate_revenue_by_entity(
        self, revenue_records: list[dict]
    ) -> dict:
        """Revenue breakdown by entity with sub-entity detail."""
        by_entity: dict[str, dict] = {}
        for record in revenue_records:
            entity_id = record.get("entity_id", "unknown")
            sub_entity_id = record.get("sub_entity_id")
            amount = Decimal(str(record.get("gross_amount", 0)))

            if entity_id not in by_entity:
                by_entity[entity_id] = {"total": Decimal("0"), "sub_entities": {}}
            by_entity[entity_id]["total"] += amount

            if sub_entity_id:
                sub = by_entity[entity_id]["sub_entities"]
                sub[sub_entity_id] = sub.get(sub_entity_id, Decimal("0")) + amount

        return {
            entity_id: {
                "total": float(data["total"]),
                "sub_entities": {k: float(v) for k, v in data["sub_entities"].items()},
            }
            for entity_id, data in by_entity.items()
        }

    def calculate_growth_rate(
        self,
        current_period_revenue: Decimal,
        prior_period_revenue: Decimal,
    ) -> dict:
        """Calculate organic growth rate between periods."""
        if prior_period_revenue > 0:
            growth_pct = (
                (current_period_revenue - prior_period_revenue) / prior_period_revenue * 100
            )
        else:
            growth_pct = Decimal("0")
        return {
            "current": float(current_period_revenue),
            "prior": float(prior_period_revenue),
            "change": float(current_period_revenue - prior_period_revenue),
            "growth_pct": float(growth_pct),
        }


class ProfitabilityAnalytics:
    """Profitability analysis at all levels."""

    def calculate_entity_profitability(
        self,
        revenue: Decimal,
        advisor_compensation: Decimal,
        operating_expenses: Decimal,
        lns_charge_rate: Decimal = Decimal("0.045"),
    ) -> dict:
        """Calculate entity-level profitability metrics."""
        lns_charge = (revenue * lns_charge_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        gross_margin = revenue - advisor_compensation
        net_income = gross_margin - operating_expenses - lns_charge

        return {
            "revenue": float(revenue),
            "advisor_compensation": float(advisor_compensation),
            "gross_margin": float(gross_margin),
            "gross_margin_pct": float((gross_margin / revenue * 100) if revenue > 0 else 0),
            "operating_expenses": float(operating_expenses),
            "lns_charge": float(lns_charge),
            "lns_charge_rate": float(lns_charge_rate),
            "net_income": float(net_income),
            "net_margin_pct": float((net_income / revenue * 100) if revenue > 0 else 0),
            "compensation_ratio": float(
                (advisor_compensation / revenue * 100) if revenue > 0 else 0
            ),
        }

    def calculate_advisor_profitability(
        self,
        advisor_gdc: Decimal,
        advisor_payout: Decimal,
        allocated_expenses: Decimal = Decimal("0"),
    ) -> dict:
        """Calculate individual advisor profitability to the firm."""
        firm_gross = advisor_gdc - advisor_payout
        firm_net = firm_gross - allocated_expenses
        return {
            "advisor_gdc": float(advisor_gdc),
            "advisor_payout": float(advisor_payout),
            "firm_gross_revenue": float(firm_gross),
            "allocated_expenses": float(allocated_expenses),
            "firm_net_revenue": float(firm_net),
            "firm_margin_pct": float(
                (firm_net / advisor_gdc * 100) if advisor_gdc > 0 else 0
            ),
            "payout_ratio": float(
                (advisor_payout / advisor_gdc * 100) if advisor_gdc > 0 else 0
            ),
        }

    def compare_advisor_types(
        self,
        by_type: dict[str, dict],
    ) -> dict:
        """Compare profitability across advisor compensation types."""
        comparisons = {}
        for adv_type, data in by_type.items():
            revenue = Decimal(str(data.get("total_gdc", 0)))
            payout = Decimal(str(data.get("total_payout", 0)))
            count = data.get("count", 1)
            comparisons[adv_type] = {
                "count": count,
                "total_gdc": float(revenue),
                "total_payout": float(payout),
                "firm_revenue": float(revenue - payout),
                "avg_gdc_per_advisor": float(revenue / count) if count > 0 else 0,
                "avg_payout_ratio": float(
                    (payout / revenue * 100) if revenue > 0 else 0
                ),
                "avg_firm_revenue_per_advisor": float(
                    (revenue - payout) / count
                ) if count > 0 else 0,
            }
        return comparisons


class CompensationAnalytics:
    """Compensation metrics and analysis."""

    def calculate_compensation_summary(
        self,
        compensation_records: list[dict],
    ) -> dict:
        """Summarize compensation by type and entity."""
        by_type: dict[str, dict] = {}
        total_comp = Decimal("0")
        total_gdc = Decimal("0")

        for record in compensation_records:
            comp_type = record.get("compensation_structure", "unknown")
            payout = Decimal(str(record.get("net_payout", 0)))
            gdc = Decimal(str(record.get("gross_gdc", 0)))

            if comp_type not in by_type:
                by_type[comp_type] = {"total_payout": Decimal("0"), "total_gdc": Decimal("0"), "count": 0}
            by_type[comp_type]["total_payout"] += payout
            by_type[comp_type]["total_gdc"] += gdc
            by_type[comp_type]["count"] += 1
            total_comp += payout
            total_gdc += gdc

        return {
            "total_compensation": float(total_comp),
            "total_gdc": float(total_gdc),
            "overall_comp_ratio": float(
                (total_comp / total_gdc * 100) if total_gdc > 0 else 0
            ),
            "by_type": {
                k: {
                    "total_payout": float(v["total_payout"]),
                    "total_gdc": float(v["total_gdc"]),
                    "count": v["count"],
                    "avg_payout": float(v["total_payout"] / v["count"]) if v["count"] > 0 else 0,
                    "comp_ratio": float(
                        (v["total_payout"] / v["total_gdc"] * 100) if v["total_gdc"] > 0 else 0
                    ),
                }
                for k, v in by_type.items()
            },
        }


class EfficiencyAnalytics:
    """Operational efficiency metrics."""

    def calculate_efficiency_metrics(
        self,
        total_revenue: Decimal,
        total_aum: Decimal,
        advisor_count: int,
        employee_count: int,
        client_count: int,
        lns_charges: Decimal,
    ) -> dict:
        """Calculate key efficiency metrics."""
        return {
            "revenue_per_advisor": float(
                total_revenue / advisor_count
            ) if advisor_count > 0 else 0,
            "revenue_per_employee": float(
                total_revenue / employee_count
            ) if employee_count > 0 else 0,
            "aum_per_advisor": float(
                total_aum / advisor_count
            ) if advisor_count > 0 else 0,
            "clients_per_advisor": float(
                client_count / advisor_count
            ) if advisor_count > 0 else 0,
            "lns_as_pct_of_revenue": float(
                (lns_charges / total_revenue * 100) if total_revenue > 0 else 0
            ),
            "operating_expense_ratio": 0.0,  # To be calculated with full expense data
        }


class LCMAnalytics:
    """LCM-specific dependency and volatility analysis."""

    def analyze_lcm_dependency(
        self,
        lcm_revenue_by_year: dict[int, dict],
        total_revenue_by_year: dict[int, Decimal],
    ) -> dict:
        """Analyze LASI's dependency on LCM revenue streams."""
        yearly_analysis = {}
        for year, lcm_data in lcm_revenue_by_year.items():
            total = total_revenue_by_year.get(year, Decimal("0"))
            fee_rev = Decimal(str(lcm_data.get("fee_revenue", 0)))
            carry = Decimal(str(lcm_data.get("carried_interest", 0)))
            lcm_total = fee_rev + carry

            yearly_analysis[year] = {
                "fee_revenue": float(fee_rev),
                "carried_interest": float(carry),
                "lcm_total": float(lcm_total),
                "total_lasi_revenue": float(total),
                "lcm_as_pct": float((lcm_total / total * 100) if total > 0 else 0),
                "carry_as_pct": float((carry / total * 100) if total > 0 else 0),
                "carry_present": carry > 0,
            }

        carry_years = sum(1 for y in yearly_analysis.values() if y["carry_present"])
        return {
            "yearly_analysis": yearly_analysis,
            "years_with_carry": carry_years,
            "total_years": len(yearly_analysis),
            "carry_frequency_pct": (
                carry_years / len(yearly_analysis) * 100 if yearly_analysis else 0
            ),
        }

    def calculate_carry_impact_scenarios(
        self,
        base_revenue: Decimal,
        base_expenses: Decimal,
    ) -> dict:
        """Model impact of different carried interest scenarios on profitability."""
        scenarios = {
            "no_carry": Decimal("0"),
            "low_carry_1pct": base_revenue * Decimal("0.01"),
            "low_carry_2pct": base_revenue * Decimal("0.02"),
            "moderate_carry_3pct": base_revenue * Decimal("0.03"),
            "high_carry_5pct": base_revenue * Decimal("0.05"),
        }
        results = {}
        for name, carry_amount in scenarios.items():
            total_rev = base_revenue + carry_amount
            net_income = total_rev - base_expenses
            results[name] = {
                "carried_interest": float(carry_amount),
                "total_revenue": float(total_rev),
                "net_income": float(net_income),
                "net_margin_pct": float(
                    (net_income / total_rev * 100) if total_rev > 0 else 0
                ),
                "incremental_impact": float(carry_amount),
            }
        return results


class AnalyticsService:
    """Unified analytics service aggregating all analytics engines."""

    def __init__(self) -> None:
        self.revenue = RevenueAnalytics()
        self.profitability = ProfitabilityAnalytics()
        self.compensation = CompensationAnalytics()
        self.efficiency = EfficiencyAnalytics()
        self.lcm = LCMAnalytics()

    def generate_division_dashboard(
        self,
        revenue_records: list[dict],
        compensation_records: list[dict],
        total_aum: Decimal,
        advisor_count: int,
        employee_count: int,
        client_count: int,
        lns_charges: Decimal,
        period: str,
    ) -> DashboardData:
        """Generate LASI Division consolidated dashboard."""
        revenue_summary = self.revenue.calculate_total_revenue(revenue_records)
        comp_summary = self.compensation.calculate_compensation_summary(compensation_records)
        entity_revenue = self.revenue.calculate_revenue_by_entity(revenue_records)
        efficiency = self.efficiency.calculate_efficiency_metrics(
            Decimal(str(revenue_summary["total_revenue"])),
            total_aum,
            advisor_count,
            employee_count,
            client_count,
            lns_charges,
        )

        return DashboardData(
            level="division",
            entity_name="LASI Division",
            period=period,
            metrics=[
                MetricResult(
                    metric_name="total_revenue",
                    value=revenue_summary["total_revenue"],
                    period=period,
                ),
                MetricResult(
                    metric_name="total_compensation",
                    value=comp_summary["total_compensation"],
                    period=period,
                ),
                MetricResult(
                    metric_name="lns_charges",
                    value=float(lns_charges),
                    period=period,
                ),
            ],
        )
