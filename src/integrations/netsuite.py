"""NetSuite REST API integration for financial data sync.

Handles:
- Multi-entity GL data import
- Chart of accounts sync
- AR/AP data retrieval
- Sub-entity (department/class) mapping
- Daily/weekly scheduled sync
"""

import hashlib
import hmac
import time
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import settings


class NetSuiteAuth:
    """OAuth 1.0 authentication for NetSuite REST API."""

    def __init__(self) -> None:
        self.account_id = settings.netsuite_account_id
        self.consumer_key = settings.netsuite_consumer_key
        self.consumer_secret = settings.netsuite_consumer_secret
        self.token_id = settings.netsuite_token_id
        self.token_secret = settings.netsuite_token_secret
        self.base_url = settings.netsuite_base_url or (
            f"https://{self.account_id}.suitetalk.api.netsuite.com"
        )

    def _generate_nonce(self) -> str:
        return uuid.uuid4().hex

    def _generate_timestamp(self) -> str:
        return str(int(time.time()))

    def _generate_signature(
        self, method: str, url: str, nonce: str, timestamp: str
    ) -> str:
        """Generate OAuth 1.0 signature for NetSuite."""
        base_string = "&".join([
            method.upper(),
            httpx.URL(url).raw_path.decode() if isinstance(url, str) else url,
            "&".join([
                f"oauth_consumer_key={self.consumer_key}",
                f"oauth_nonce={nonce}",
                f"oauth_signature_method=HMAC-SHA256",
                f"oauth_timestamp={timestamp}",
                f"oauth_token={self.token_id}",
                f"oauth_version=1.0",
            ]),
        ])
        signing_key = f"{self.consumer_secret}&{self.token_secret}"
        signature = hmac.new(
            signing_key.encode(), base_string.encode(), hashlib.sha256
        ).hexdigest()
        return signature

    def get_auth_header(self, method: str, url: str) -> dict[str, str]:
        """Generate OAuth authorization header."""
        nonce = self._generate_nonce()
        timestamp = self._generate_timestamp()
        signature = self._generate_signature(method, url, nonce, timestamp)

        auth_header = (
            f'OAuth realm="{self.account_id}",'
            f'oauth_consumer_key="{self.consumer_key}",'
            f'oauth_token="{self.token_id}",'
            f'oauth_nonce="{nonce}",'
            f'oauth_timestamp="{timestamp}",'
            f'oauth_signature_method="HMAC-SHA256",'
            f'oauth_version="1.0",'
            f'oauth_signature="{signature}"'
        )
        return {"Authorization": auth_header}


class NetSuiteClient:
    """Client for NetSuite REST/SuiteQL API interactions."""

    def __init__(self) -> None:
        self.auth = NetSuiteAuth()
        self.base_url = self.auth.base_url

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def _request(
        self, method: str, endpoint: str, params: dict | None = None, json: dict | None = None
    ) -> dict[str, Any]:
        """Make authenticated request to NetSuite."""
        url = f"{self.base_url}{endpoint}"
        headers = self.auth.get_auth_header(method, url)
        headers["Content-Type"] = "application/json"
        headers["Prefer"] = "transient"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=method, url=url, headers=headers, params=params, json=json
            )
            response.raise_for_status()
            return response.json()

    async def execute_suiteql(self, query: str, limit: int = 1000, offset: int = 0) -> dict:
        """Execute a SuiteQL query against NetSuite."""
        return await self._request(
            "POST",
            "/services/rest/query/v1/suiteql",
            params={"limit": limit, "offset": offset},
            json={"q": query},
        )

    async def get_subsidiaries(self) -> list[dict]:
        """Fetch all subsidiaries (entities) from NetSuite."""
        result = await self.execute_suiteql(
            "SELECT id, name, legalname, isinactive, parent "
            "FROM subsidiary WHERE isinactive = 'F' ORDER BY name"
        )
        return result.get("items", [])

    async def get_chart_of_accounts(self, subsidiary_id: str | None = None) -> list[dict]:
        """Fetch chart of accounts, optionally filtered by subsidiary."""
        query = (
            "SELECT id, acctnumber, acctname, accttype, parent, isinactive "
            "FROM account WHERE isinactive = 'F'"
        )
        if subsidiary_id:
            query += f" AND subsidiary = '{subsidiary_id}'"
        query += " ORDER BY acctnumber"
        result = await self.execute_suiteql(query)
        return result.get("items", [])

    async def get_gl_entries(
        self,
        subsidiary_id: str,
        start_date: date,
        end_date: date,
        limit: int = 1000,
        offset: int = 0,
    ) -> list[dict]:
        """Fetch general ledger entries for a subsidiary within a date range."""
        query = (
            "SELECT tl.id, tl.transaction, tl.account, tl.amount, "
            "tl.debit, tl.credit, tl.memo, tl.department, tl.class, "
            "t.trandate, t.tranid, t.type, t.subsidiary "
            "FROM transactionline tl "
            "INNER JOIN transaction t ON tl.transaction = t.id "
            f"WHERE t.subsidiary = '{subsidiary_id}' "
            f"AND t.trandate >= '{start_date.isoformat()}' "
            f"AND t.trandate <= '{end_date.isoformat()}' "
            "AND t.posting = 'T' "
            "ORDER BY t.trandate, tl.id"
        )
        result = await self.execute_suiteql(query, limit=limit, offset=offset)
        return result.get("items", [])

    async def get_gl_entries_all(
        self, subsidiary_id: str, start_date: date, end_date: date
    ) -> list[dict]:
        """Fetch all GL entries with pagination."""
        all_entries: list[dict] = []
        offset = 0
        limit = 1000
        while True:
            batch = await self.get_gl_entries(
                subsidiary_id, start_date, end_date, limit=limit, offset=offset
            )
            all_entries.extend(batch)
            if len(batch) < limit:
                break
            offset += limit
        return all_entries

    async def get_revenue_by_period(
        self, subsidiary_id: str, period: str
    ) -> list[dict]:
        """Fetch revenue summary by account for a period (YYYY-MM)."""
        year, month = period.split("-")
        query = (
            "SELECT tl.account, a.acctname, SUM(tl.amount) as total "
            "FROM transactionline tl "
            "INNER JOIN transaction t ON tl.transaction = t.id "
            "INNER JOIN account a ON tl.account = a.id "
            f"WHERE t.subsidiary = '{subsidiary_id}' "
            f"AND EXTRACT(YEAR FROM t.trandate) = {year} "
            f"AND EXTRACT(MONTH FROM t.trandate) = {month} "
            "AND a.accttype = 'Income' AND t.posting = 'T' "
            "GROUP BY tl.account, a.acctname ORDER BY a.acctname"
        )
        result = await self.execute_suiteql(query)
        return result.get("items", [])

    async def get_expense_by_period(
        self, subsidiary_id: str, period: str
    ) -> list[dict]:
        """Fetch expense summary by account for a period (YYYY-MM)."""
        year, month = period.split("-")
        query = (
            "SELECT tl.account, a.acctname, SUM(tl.amount) as total "
            "FROM transactionline tl "
            "INNER JOIN transaction t ON tl.transaction = t.id "
            "INNER JOIN account a ON tl.account = a.id "
            f"WHERE t.subsidiary = '{subsidiary_id}' "
            f"AND EXTRACT(YEAR FROM t.trandate) = {year} "
            f"AND EXTRACT(MONTH FROM t.trandate) = {month} "
            "AND a.accttype IN ('Expense', 'OtherExpense', 'CostOfGoodsSold') "
            "AND t.posting = 'T' "
            "GROUP BY tl.account, a.acctname ORDER BY a.acctname"
        )
        result = await self.execute_suiteql(query)
        return result.get("items", [])

    async def get_payroll_data(
        self, subsidiary_id: str, start_date: date, end_date: date
    ) -> list[dict]:
        """Fetch payroll journal entries for compensation reconciliation."""
        query = (
            "SELECT tl.id, tl.transaction, tl.account, tl.amount, "
            "tl.entity, tl.department, tl.memo, "
            "t.trandate, t.tranid "
            "FROM transactionline tl "
            "INNER JOIN transaction t ON tl.transaction = t.id "
            f"WHERE t.subsidiary = '{subsidiary_id}' "
            f"AND t.trandate >= '{start_date.isoformat()}' "
            f"AND t.trandate <= '{end_date.isoformat()}' "
            "AND t.type = 'Journal' "
            "AND t.posting = 'T' "
            "ORDER BY t.trandate"
        )
        result = await self.execute_suiteql(query)
        return result.get("items", [])

    async def get_intercompany_transactions(
        self, start_date: date, end_date: date
    ) -> list[dict]:
        """Fetch intercompany elimination entries."""
        query = (
            "SELECT tl.id, tl.transaction, tl.account, tl.amount, "
            "tl.entity, tl.department, tl.memo, "
            "t.trandate, t.subsidiary, t.type "
            "FROM transactionline tl "
            "INNER JOIN transaction t ON tl.transaction = t.id "
            f"WHERE t.trandate >= '{start_date.isoformat()}' "
            f"AND t.trandate <= '{end_date.isoformat()}' "
            "AND tl.eliminate = 'T' AND t.posting = 'T' "
            "ORDER BY t.trandate"
        )
        result = await self.execute_suiteql(query)
        return result.get("items", [])


class NetSuiteSyncService:
    """Orchestrates data sync between NetSuite and the local database."""

    def __init__(self) -> None:
        self.client = NetSuiteClient()

    async def sync_chart_of_accounts(self, entity_netsuite_id: str) -> dict[str, int]:
        """Sync chart of accounts for an entity."""
        accounts = await self.client.get_chart_of_accounts(entity_netsuite_id)
        return {
            "fetched": len(accounts),
            "created": 0,
            "updated": 0,
            "source": "netsuite",
        }

    async def sync_gl_entries(
        self, entity_netsuite_id: str, start_date: date, end_date: date
    ) -> dict[str, int]:
        """Sync GL entries for an entity and date range."""
        entries = await self.client.get_gl_entries_all(entity_netsuite_id, start_date, end_date)
        return {
            "fetched": len(entries),
            "created": 0,
            "updated": 0,
            "source": "netsuite",
        }

    async def full_sync(
        self, entity_netsuite_ids: list[str], start_date: date, end_date: date
    ) -> dict[str, Any]:
        """Run full sync for all specified entities."""
        results = {}
        for entity_id in entity_netsuite_ids:
            coa_result = await self.sync_chart_of_accounts(entity_id)
            gl_result = await self.sync_gl_entries(entity_id, start_date, end_date)
            results[entity_id] = {"chart_of_accounts": coa_result, "gl_entries": gl_result}
        return results
