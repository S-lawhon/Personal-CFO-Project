"""Weekly reporting package generation and automation.

Report types:
- LASI Division Summary
- Entity Reports (Intrua, LFG, Securities, Investments)
- Advisor Performance Reports
- Intercompany Summary
- Risk & Alert Report
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any


@dataclass
class ReportSection:
    """A section within a report."""

    title: str
    data: dict | list
    charts: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class WeeklyReport:
    """Complete weekly report package."""

    report_name: str
    report_date: date
    period: str
    sections: list[ReportSection] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


class WeeklyReportGenerator:
    """Generates the weekly reporting package for LASI division."""

    def generate_division_summary(
        self,
        report_date: date,
        revenue_data: dict,
        expense_data: dict,
        compensation_data: dict,
        lns_data: dict,
        lcm_data: dict,
        prior_week_data: dict | None = None,
    ) -> WeeklyReport:
        """Generate LASI Division Summary report."""
        sections = []

        # Revenue overview
        current_rev = Decimal(str(revenue_data.get("total", 0)))
        prior_rev = Decimal(str((prior_week_data or {}).get("total_revenue", 0)))
        wow_change = current_rev - prior_rev if prior_rev > 0 else Decimal("0")

        sections.append(ReportSection(
            title="Revenue Overview",
            data={
                "current_week_revenue": float(current_rev),
                "prior_week_revenue": float(prior_rev),
                "wow_change": float(wow_change),
                "wow_change_pct": float(
                    (wow_change / prior_rev * 100) if prior_rev > 0 else 0
                ),
                "mtd_revenue": revenue_data.get("mtd", 0),
                "qtd_revenue": revenue_data.get("qtd", 0),
                "ytd_revenue": revenue_data.get("ytd", 0),
                "by_entity": revenue_data.get("by_entity", {}),
            },
        ))

        # Compensation summary
        sections.append(ReportSection(
            title="Compensation Summary",
            data=compensation_data,
        ))

        # LNS charges
        sections.append(ReportSection(
            title="LNS Charges",
            data={
                "current_rate": lns_data.get("rate", 0.045),
                "ytd_charges": lns_data.get("ytd_total", 0),
                "as_pct_of_revenue": lns_data.get("as_pct", 0),
            },
        ))

        # LCM revenue update
        sections.append(ReportSection(
            title="LCM Revenue Update",
            data={
                "ytd_fee_revenue": lcm_data.get("fee_revenue", 0),
                "ytd_carried_interest": lcm_data.get("carried_interest", 0),
                "lcm_total": lcm_data.get("total", 0),
            },
        ))

        # Highlights and lowlights
        highlights = self._generate_highlights(revenue_data, compensation_data)
        sections.append(ReportSection(
            title="Key Highlights",
            data={"highlights": highlights["highlights"], "lowlights": highlights["lowlights"]},
        ))

        return WeeklyReport(
            report_name="LASI Division Weekly Summary",
            report_date=report_date,
            period=report_date.strftime("%Y-W%W"),
            sections=sections,
            metadata={"generated_at": datetime.now().isoformat(), "version": "1.0"},
        )

    def generate_entity_report(
        self,
        report_date: date,
        entity_name: str,
        entity_id: str,
        revenue_data: dict,
        budget_data: dict,
        advisor_data: list[dict],
        sub_entity_data: list[dict],
    ) -> WeeklyReport:
        """Generate entity-level report (Intrua, LFG, etc.)."""
        sections = []

        # Entity performance vs budget
        sections.append(ReportSection(
            title=f"{entity_name} Performance vs Budget",
            data={
                "actual_revenue": revenue_data.get("total", 0),
                "budget_revenue": budget_data.get("revenue", 0),
                "variance": revenue_data.get("total", 0) - budget_data.get("revenue", 0),
                "variance_pct": (
                    (revenue_data.get("total", 0) - budget_data.get("revenue", 0))
                    / budget_data.get("revenue", 1) * 100
                ) if budget_data.get("revenue", 0) else 0,
            },
        ))

        # Revenue breakdown
        sections.append(ReportSection(
            title="Revenue Breakdown",
            data=revenue_data,
        ))

        # Advisor highlights
        sections.append(ReportSection(
            title="Advisor Performance Highlights",
            data={"advisors": advisor_data},
        ))

        # Sub-entity performance
        if sub_entity_data:
            sections.append(ReportSection(
                title="Sub-Entity Performance (Acquisitions)",
                data={"sub_entities": sub_entity_data},
            ))

        return WeeklyReport(
            report_name=f"{entity_name} Weekly Report",
            report_date=report_date,
            period=report_date.strftime("%Y-W%W"),
            sections=sections,
        )

    def generate_advisor_performance_report(
        self,
        report_date: date,
        advisors: list[dict],
    ) -> WeeklyReport:
        """Generate advisor performance report with rankings."""
        # Sort by GDC
        sorted_by_gdc = sorted(advisors, key=lambda a: a.get("ytd_gdc", 0), reverse=True)
        top_performers = sorted_by_gdc[:10]
        bottom_performers = sorted_by_gdc[-5:] if len(sorted_by_gdc) > 5 else []

        # Identify at-risk advisors
        at_risk = [
            a for a in advisors
            if a.get("below_budget", False) or a.get("missing_growth_target", False)
        ]

        sections = [
            ReportSection(
                title="Top Performers",
                data={"advisors": top_performers},
            ),
            ReportSection(
                title="Bottom Performers / At Risk",
                data={"bottom": bottom_performers, "at_risk": at_risk},
            ),
            ReportSection(
                title="GDC Tracking & Tier Status",
                data={
                    "total_advisors": len(advisors),
                    "total_ytd_gdc": sum(a.get("ytd_gdc", 0) for a in advisors),
                    "avg_gdc_per_advisor": (
                        sum(a.get("ytd_gdc", 0) for a in advisors) / len(advisors)
                        if advisors else 0
                    ),
                },
            ),
        ]

        return WeeklyReport(
            report_name="Advisor Performance Report",
            report_date=report_date,
            period=report_date.strftime("%Y-W%W"),
            sections=sections,
        )

    def generate_intercompany_report(
        self,
        report_date: date,
        lns_data: dict,
        investment_div_data: dict,
        lcm_data: dict,
    ) -> WeeklyReport:
        """Generate intercompany reconciliation summary."""
        sections = [
            ReportSection(
                title="LNS Charges YTD",
                data=lns_data,
            ),
            ReportSection(
                title="Investment Division Allocations",
                data=investment_div_data,
            ),
            ReportSection(
                title="LCM Revenue YTD",
                data=lcm_data,
            ),
        ]

        return WeeklyReport(
            report_name="Intercompany Summary",
            report_date=report_date,
            period=report_date.strftime("%Y-W%W"),
            sections=sections,
        )

    def generate_risk_alert_report(
        self,
        report_date: date,
        alerts: list[dict],
    ) -> WeeklyReport:
        """Generate risk and alert summary report."""
        critical = [a for a in alerts if a.get("severity") == "critical"]
        warnings = [a for a in alerts if a.get("severity") == "warning"]
        info = [a for a in alerts if a.get("severity") == "info"]

        sections = [
            ReportSection(
                title="Critical Alerts",
                data={"alerts": critical, "count": len(critical)},
            ),
            ReportSection(
                title="Warnings",
                data={"alerts": warnings, "count": len(warnings)},
            ),
            ReportSection(
                title="Informational",
                data={"alerts": info, "count": len(info)},
            ),
            ReportSection(
                title="Summary",
                data={
                    "total_alerts": len(alerts),
                    "critical_count": len(critical),
                    "warning_count": len(warnings),
                    "categories": self._categorize_alerts(alerts),
                },
            ),
        ]

        return WeeklyReport(
            report_name="Risk & Alert Report",
            report_date=report_date,
            period=report_date.strftime("%Y-W%W"),
            sections=sections,
        )

    def generate_full_weekly_package(
        self,
        report_date: date,
        division_data: dict,
        entity_data: dict[str, dict],
        advisor_data: list[dict],
        intercompany_data: dict,
        alerts: list[dict],
    ) -> dict[str, WeeklyReport]:
        """Generate the complete weekly reporting package."""
        reports = {}

        # Division summary
        reports["division_summary"] = self.generate_division_summary(
            report_date=report_date,
            revenue_data=division_data.get("revenue", {}),
            expense_data=division_data.get("expenses", {}),
            compensation_data=division_data.get("compensation", {}),
            lns_data=division_data.get("lns", {}),
            lcm_data=division_data.get("lcm", {}),
        )

        # Entity reports
        for entity_name, data in entity_data.items():
            reports[f"entity_{entity_name}"] = self.generate_entity_report(
                report_date=report_date,
                entity_name=entity_name,
                entity_id=data.get("id", ""),
                revenue_data=data.get("revenue", {}),
                budget_data=data.get("budget", {}),
                advisor_data=data.get("advisors", []),
                sub_entity_data=data.get("sub_entities", []),
            )

        # Advisor performance
        reports["advisor_performance"] = self.generate_advisor_performance_report(
            report_date=report_date,
            advisors=advisor_data,
        )

        # Intercompany
        reports["intercompany"] = self.generate_intercompany_report(
            report_date=report_date,
            lns_data=intercompany_data.get("lns", {}),
            investment_div_data=intercompany_data.get("investment_division", {}),
            lcm_data=intercompany_data.get("lcm", {}),
        )

        # Risk & alerts
        reports["risk_alerts"] = self.generate_risk_alert_report(
            report_date=report_date,
            alerts=alerts,
        )

        return reports

    def _generate_highlights(
        self, revenue_data: dict, compensation_data: dict
    ) -> dict:
        """Auto-generate highlights and lowlights from data."""
        highlights = []
        lowlights = []

        ytd_rev = revenue_data.get("ytd", 0)
        if ytd_rev > 0:
            highlights.append(f"YTD revenue: ${ytd_rev:,.0f}")

        return {"highlights": highlights, "lowlights": lowlights}

    def _categorize_alerts(self, alerts: list[dict]) -> dict:
        """Categorize alerts by type."""
        categories: dict[str, int] = {}
        for alert in alerts:
            cat = alert.get("alert_type", "other")
            categories[cat] = categories.get(cat, 0) + 1
        return categories


class ReportExportService:
    """Handles exporting reports to various formats."""

    def to_dict(self, report: WeeklyReport) -> dict:
        """Convert report to dictionary for JSON/API response."""
        return {
            "report_name": report.report_name,
            "report_date": report.report_date.isoformat(),
            "period": report.period,
            "sections": [
                {
                    "title": s.title,
                    "data": s.data,
                    "notes": s.notes,
                }
                for s in report.sections
            ],
            "metadata": report.metadata,
        }

    def to_excel_data(self, report: WeeklyReport) -> list[dict]:
        """Prepare report data for Excel export."""
        sheets = []
        for section in report.sections:
            sheets.append({
                "sheet_name": section.title[:31],  # Excel sheet name limit
                "data": section.data,
            })
        return sheets
