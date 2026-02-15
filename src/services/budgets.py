"""Budget and forecasting service.

Handles:
- Annual budget creation by entity and sub-entity
- Advisor-level budgeting
- Rolling 12-month forecasts
- Scenario-based forecasts
- Dynamic reforecasting on trigger events
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


@dataclass
class BudgetResult:
    """Result from budget creation or update."""

    entity_id: str
    fiscal_year: int
    total_revenue: float
    total_expenses: float
    total_compensation: float
    lns_charge: float
    net_income: float
    line_items: list[dict] = field(default_factory=list)


@dataclass
class ForecastResult:
    """Result from forecast generation."""

    scenario: str
    periods: list[str]
    revenue_forecast: list[float]
    expense_forecast: list[float]
    net_income_forecast: list[float]
    assumptions: dict = field(default_factory=dict)


class BudgetService:
    """Entity and advisor-level budget management."""

    def create_entity_budget(
        self,
        entity_id: str,
        fiscal_year: int,
        revenue_by_month: list[Decimal],
        expense_by_month: list[Decimal],
        compensation_by_month: list[Decimal],
        lns_rate: Decimal = Decimal("0.045"),
    ) -> BudgetResult:
        """Create annual budget with monthly breakdowns."""
        total_revenue = sum(revenue_by_month)
        total_expenses = sum(expense_by_month)
        total_comp = sum(compensation_by_month)
        lns_charge = (total_revenue * lns_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        net_income = total_revenue - total_expenses - total_comp - lns_charge

        line_items = []
        for i, (rev, exp, comp) in enumerate(
            zip(revenue_by_month, expense_by_month, compensation_by_month)
        ):
            month = i + 1
            period = f"{fiscal_year}-{month:02d}"
            monthly_lns = (rev * lns_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            line_items.append({
                "period": period,
                "revenue": float(rev),
                "expenses": float(exp),
                "compensation": float(comp),
                "lns_charge": float(monthly_lns),
                "net_income": float(rev - exp - comp - monthly_lns),
            })

        return BudgetResult(
            entity_id=entity_id,
            fiscal_year=fiscal_year,
            total_revenue=float(total_revenue),
            total_expenses=float(total_expenses),
            total_compensation=float(total_comp),
            lns_charge=float(lns_charge),
            net_income=float(net_income),
            line_items=line_items,
        )

    def calculate_budget_variance(
        self,
        budget_amount: Decimal,
        actual_amount: Decimal,
    ) -> dict:
        """Calculate variance between budget and actual."""
        variance = actual_amount - budget_amount
        variance_pct = (
            (variance / budget_amount * 100) if budget_amount != 0 else Decimal("0")
        )
        return {
            "budget": float(budget_amount),
            "actual": float(actual_amount),
            "variance": float(variance),
            "variance_pct": float(variance_pct),
            "favorable": variance > 0 if budget_amount > 0 else variance < 0,
        }

    def create_advisor_budget(
        self,
        advisor_id: str,
        entity_id: str,
        fiscal_year: int,
        comp_structure: str,
        gdc_target: Decimal,
        **kwargs: Any,
    ) -> dict:
        """Create advisor-level budget based on compensation structure."""
        if comp_structure == "intrua_w2":
            base_salary = Decimal(str(kwargs.get("base_salary", 0)))
            growth_target_pct = Decimal(str(kwargs.get("growth_target_pct", 0.10)))
            target_trueup = gdc_target * Decimal("0.20") - base_salary
            return {
                "advisor_id": advisor_id,
                "fiscal_year": fiscal_year,
                "gdc_target": float(gdc_target),
                "base_salary": float(base_salary),
                "growth_target_pct": float(growth_target_pct),
                "target_total_comp": float(gdc_target * Decimal("0.20")),
                "expected_trueup": float(max(target_trueup, Decimal("0"))),
            }
        elif comp_structure == "lfg_w2":
            production_budget = gdc_target
            expense_budget = gdc_target * Decimal("0.20")
            return {
                "advisor_id": advisor_id,
                "fiscal_year": fiscal_year,
                "production_budget": float(production_budget),
                "production_payout_30pct": float(production_budget * Decimal("0.30")),
                "expense_budget_20pct": float(expense_budget),
                "total_budget": float(production_budget * Decimal("0.50")),
                "payout_cut_trigger": float(production_budget * Decimal("0.90")),
            }
        elif comp_structure in ("intrua_1099_tiered", "intrua_1099_legacy"):
            return {
                "advisor_id": advisor_id,
                "fiscal_year": fiscal_year,
                "gdc_target": float(gdc_target),
                "projected_tier": 1 if gdc_target < 1000000 else (2 if gdc_target < 2000000 else 3),
            }
        elif comp_structure == "lfg_1099":
            staff_costs = Decimal(str(kwargs.get("estimated_staff_costs", 0)))
            gross_payout = gdc_target * Decimal("0.75")
            return {
                "advisor_id": advisor_id,
                "fiscal_year": fiscal_year,
                "gdc_target": float(gdc_target),
                "gross_payout_75pct": float(gross_payout),
                "estimated_staff_costs": float(staff_costs),
                "net_payout": float(gross_payout - staff_costs),
            }
        else:
            return {
                "advisor_id": advisor_id,
                "fiscal_year": fiscal_year,
                "gdc_target": float(gdc_target),
            }


class ForecastService:
    """Rolling forecast and dynamic reforecasting engine."""

    def generate_rolling_forecast(
        self,
        base_revenue: Decimal,
        base_expenses: Decimal,
        growth_rate: Decimal = Decimal("0.05"),
        lns_rate: Decimal = Decimal("0.045"),
        periods: int = 12,
        scenario: str = "base",
    ) -> ForecastResult:
        """Generate rolling 12-month forecast."""
        monthly_revenue = base_revenue / 12
        monthly_expenses = base_expenses / 12
        monthly_growth = (1 + growth_rate) ** (Decimal("1") / 12) - 1

        revenue_forecast = []
        expense_forecast = []
        net_forecast = []
        period_labels = []

        current_rev = monthly_revenue
        current_exp = monthly_expenses

        for i in range(periods):
            current_rev = current_rev * (1 + monthly_growth)
            lns = current_rev * lns_rate
            net = current_rev - current_exp - lns

            revenue_forecast.append(
                float(current_rev.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            )
            expense_forecast.append(float(current_exp.quantize(Decimal("0.01"))))
            net_forecast.append(float(net.quantize(Decimal("0.01"))))
            period_labels.append(f"M+{i+1}")

        return ForecastResult(
            scenario=scenario,
            periods=period_labels,
            revenue_forecast=revenue_forecast,
            expense_forecast=expense_forecast,
            net_income_forecast=net_forecast,
            assumptions={
                "annual_growth_rate": float(growth_rate),
                "lns_rate": float(lns_rate),
                "base_monthly_revenue": float(monthly_revenue),
                "base_monthly_expenses": float(monthly_expenses),
            },
        )

    def reforecast_on_event(
        self,
        current_forecast: ForecastResult,
        event_type: str,
        event_data: dict,
    ) -> ForecastResult:
        """Trigger reforecast based on material event."""
        # Adjust forecast based on event type
        adjustments = {
            "lcm_carry_received": self._adjust_for_lcm_carry,
            "advisor_departure": self._adjust_for_advisor_loss,
            "acquisition_closing": self._adjust_for_acquisition,
            "market_movement": self._adjust_for_market,
        }

        adjust_fn = adjustments.get(event_type)
        if adjust_fn:
            return adjust_fn(current_forecast, event_data)
        return current_forecast

    def _adjust_for_lcm_carry(
        self, forecast: ForecastResult, data: dict
    ) -> ForecastResult:
        """Adjust forecast after receiving LCM carried interest."""
        carry_amount = data.get("amount", 0)
        new_revenue = [r + carry_amount / len(forecast.revenue_forecast)
                       for r in forecast.revenue_forecast]
        lns_rate = forecast.assumptions.get("lns_rate", 0.045)
        new_net = [
            r - e - (r * lns_rate)
            for r, e in zip(new_revenue, forecast.expense_forecast)
        ]
        return ForecastResult(
            scenario="reforecast_lcm_carry",
            periods=forecast.periods,
            revenue_forecast=new_revenue,
            expense_forecast=forecast.expense_forecast,
            net_income_forecast=new_net,
            assumptions={
                **forecast.assumptions,
                "trigger": "lcm_carry_received",
                "carry_amount": carry_amount,
            },
        )

    def _adjust_for_advisor_loss(
        self, forecast: ForecastResult, data: dict
    ) -> ForecastResult:
        """Adjust forecast for advisor departure."""
        revenue_impact = data.get("annual_revenue_loss", 0)
        monthly_impact = revenue_impact / 12
        new_revenue = [r - monthly_impact for r in forecast.revenue_forecast]
        lns_rate = forecast.assumptions.get("lns_rate", 0.045)
        new_net = [
            r - e - (r * lns_rate)
            for r, e in zip(new_revenue, forecast.expense_forecast)
        ]
        return ForecastResult(
            scenario="reforecast_advisor_loss",
            periods=forecast.periods,
            revenue_forecast=new_revenue,
            expense_forecast=forecast.expense_forecast,
            net_income_forecast=new_net,
            assumptions={
                **forecast.assumptions,
                "trigger": "advisor_departure",
                "revenue_loss": revenue_impact,
            },
        )

    def _adjust_for_acquisition(
        self, forecast: ForecastResult, data: dict
    ) -> ForecastResult:
        """Adjust forecast for new acquisition."""
        new_revenue = data.get("annual_revenue", 0)
        monthly_new = new_revenue / 12
        new_expenses = data.get("annual_expenses", 0)
        monthly_new_exp = new_expenses / 12
        adjusted_rev = [r + monthly_new for r in forecast.revenue_forecast]
        adjusted_exp = [e + monthly_new_exp for e in forecast.expense_forecast]
        lns_rate = forecast.assumptions.get("lns_rate", 0.045)
        new_net = [
            r - e - (r * lns_rate)
            for r, e in zip(adjusted_rev, adjusted_exp)
        ]
        return ForecastResult(
            scenario="reforecast_acquisition",
            periods=forecast.periods,
            revenue_forecast=adjusted_rev,
            expense_forecast=adjusted_exp,
            net_income_forecast=new_net,
            assumptions={
                **forecast.assumptions,
                "trigger": "acquisition_closing",
                "new_revenue": new_revenue,
            },
        )

    def _adjust_for_market(
        self, forecast: ForecastResult, data: dict
    ) -> ForecastResult:
        """Adjust forecast for market movement."""
        market_change_pct = data.get("market_change_pct", 0) / 100
        adjusted_rev = [r * (1 + market_change_pct) for r in forecast.revenue_forecast]
        lns_rate = forecast.assumptions.get("lns_rate", 0.045)
        new_net = [
            r - e - (r * lns_rate)
            for r, e in zip(adjusted_rev, forecast.expense_forecast)
        ]
        return ForecastResult(
            scenario="reforecast_market",
            periods=forecast.periods,
            revenue_forecast=adjusted_rev,
            expense_forecast=forecast.expense_forecast,
            net_income_forecast=new_net,
            assumptions={
                **forecast.assumptions,
                "trigger": "market_movement",
                "market_change_pct": data.get("market_change_pct", 0),
            },
        )
