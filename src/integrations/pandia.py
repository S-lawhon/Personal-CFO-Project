"""Pandia commission tracking system integration.

Handles:
- GDC (Gross Dealer Concession) data import by advisor
- LCM carried interest extraction
- Commission reconciliation to GL
"""

from datetime import date
from decimal import Decimal
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import settings


class PandiaClient:
    """Client for Pandia API interactions."""

    def __init__(self) -> None:
        self.base_url = settings.pandia_api_url
        self.api_key = settings.pandia_api_key

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _request(
        self, method: str, endpoint: str, params: dict | None = None
    ) -> dict[str, Any]:
        """Make authenticated request to Pandia."""
        url = f"{self.base_url}{endpoint}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=method, url=url, headers=self._headers(), params=params
            )
            response.raise_for_status()
            return response.json()

    async def get_advisor_gdc(
        self, advisor_id: str, start_date: date, end_date: date
    ) -> dict[str, Any]:
        """Fetch GDC data for a specific advisor."""
        return await self._request(
            "GET",
            f"/api/v1/advisors/{advisor_id}/gdc",
            params={"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )

    async def get_all_advisor_gdc(
        self, start_date: date, end_date: date
    ) -> list[dict[str, Any]]:
        """Fetch GDC data for all advisors in a period."""
        result = await self._request(
            "GET",
            "/api/v1/gdc/summary",
            params={"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )
        return result.get("advisors", [])

    async def get_commission_detail(
        self, start_date: date, end_date: date
    ) -> list[dict[str, Any]]:
        """Fetch detailed commission records for reconciliation."""
        result = await self._request(
            "GET",
            "/api/v1/commissions",
            params={"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )
        return result.get("commissions", [])

    async def get_lcm_carried_interest(
        self, fiscal_year: int
    ) -> list[dict[str, Any]]:
        """
        Extract LCM carried interest from commission grid.
        Carried interest is lumpy: $0 in some years, ~3-5% of LASI revenue in others.
        """
        result = await self._request(
            "GET",
            "/api/v1/lcm/carried-interest",
            params={"fiscal_year": fiscal_year},
        )
        return result.get("carried_interest", [])

    async def get_advisor_production_ytd(self, advisor_id: str) -> dict[str, Any]:
        """Fetch year-to-date production for an advisor."""
        return await self._request(
            "GET",
            f"/api/v1/advisors/{advisor_id}/production/ytd",
        )

    async def get_payout_detail(
        self, start_date: date, end_date: date
    ) -> list[dict[str, Any]]:
        """Fetch payout detail for reconciliation to payroll."""
        result = await self._request(
            "GET",
            "/api/v1/payouts",
            params={"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )
        return result.get("payouts", [])


class PandiaSyncService:
    """Orchestrates data sync from Pandia commission system."""

    def __init__(self) -> None:
        self.client = PandiaClient()

    async def sync_advisor_gdc(
        self, start_date: date, end_date: date
    ) -> dict[str, int]:
        """Sync GDC data for all advisors."""
        advisors = await self.client.get_all_advisor_gdc(start_date, end_date)
        return {
            "advisors_fetched": len(advisors),
            "records_created": 0,
            "records_updated": 0,
        }

    async def sync_lcm_carried_interest(self, fiscal_year: int) -> dict[str, Any]:
        """Sync LCM carried interest for a fiscal year."""
        carry_data = await self.client.get_lcm_carried_interest(fiscal_year)
        total_carry = sum(Decimal(str(item.get("amount", 0))) for item in carry_data)
        return {
            "fiscal_year": fiscal_year,
            "records": len(carry_data),
            "total_carried_interest": float(total_carry),
        }

    async def sync_commissions(
        self, start_date: date, end_date: date
    ) -> dict[str, int]:
        """Sync commission detail for reconciliation."""
        commissions = await self.client.get_commission_detail(start_date, end_date)
        return {
            "commissions_fetched": len(commissions),
            "reconciled": 0,
            "discrepancies": 0,
        }
