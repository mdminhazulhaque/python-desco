#!/usr/bin/env python3
"""
DESCO (Dhaka Electric Supply Company) prepaid API client.

Core engine: construct with the portal username (mobile number) and password,
call methods, get back plain dicts (or lists of dicts). It logs in on the first
call and keeps the session cookie in memory only; no file/env I/O happens here,
so the class is safe to instantiate per-request inside FastAPI, Django, or any
web framework.

One login can own several meters. `get_accounts()` lists them; every other
method takes the internal `account_id` from that list (not the printed
account number).
"""

from datetime import timedelta, datetime
from typing import List, Dict, Any, Optional

import requests


class DescoAuthError(Exception):
    """Raised when DESCO rejects the username/password."""


class DescoPrepaid:
    """Client for the DESCO prepaid electricity account API (login required)."""

    BASE_URL = "https://prepaid.desco.org.bd"
    ENDPOINTS = {
        "login_page": "/login",
        "login": "/api/auth/login",
        # Also carries realtime-balance status; used here only to list accounts.
        "accounts": "/api/accounts/realtime-balance",
        "summary": "/api/accounts/{account_id}/summary",
        "balance": "/api/accounts/{account_id}/balance",
        "transactions": "/api/accounts/{account_id}/transactions",
        "consumption": "/api/accounts/{account_id}/consumption-comparison",
    }
    DEFAULT_HISTORY_DAYS = 335  # ~11 months
    TIMEOUT = 30

    def __init__(self, username: str, password: str) -> None:
        self.username = str(username)
        self.password = str(password)
        self._session = requests.Session()
        self._session.headers.update({"Accept": "application/json"})
        self._logged_in = False

    def login(self) -> Dict[str, Any]:
        """Log in and keep the session cookie. Returns the login response."""
        # The login page sets the XSRF-TOKEN cookie the login POST must echo.
        self._session.get(
            f"{self.BASE_URL}{self.ENDPOINTS['login_page']}", timeout=self.TIMEOUT
        ).raise_for_status()
        xsrf = self._session.cookies.get("XSRF-TOKEN", "")
        response = self._session.post(
            f"{self.BASE_URL}{self.ENDPOINTS['login']}",
            json={"username": self.username, "password": self.password},
            headers={
                "X-XSRF-TOKEN": xsrf,
                "Origin": self.BASE_URL,
                "Referer": f"{self.BASE_URL}/login",
            },
            timeout=self.TIMEOUT,
        )
        if response.status_code in (400, 401, 403):
            raise DescoAuthError("DESCO login failed: check username and password.")
        response.raise_for_status()
        data = response.json()
        if not data.get("authenticated"):
            raise DescoAuthError("DESCO login failed: check username and password.")
        self._logged_in = True
        return data

    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Any:
        if not self._logged_in:
            self.login()
        url = f"{self.BASE_URL}{endpoint}"
        response = self._session.get(url, params=params, timeout=self.TIMEOUT)
        if response.status_code == 401:
            # Session expired (it lasts 12h): log in again once and retry.
            self.login()
            response = self._session.get(url, params=params, timeout=self.TIMEOUT)
        response.raise_for_status()
        return response.json()

    def get_accounts(self) -> List[Dict[str, Any]]:
        """Return the meters this login owns as a list of dicts."""
        response = self._make_request(self.ENDPOINTS["accounts"])
        return [
            {
                "account_id": m.get("accountId"),
                "account_no": m.get("accountNo"),
                "meter_no": m.get("meterNo"),
                "meter_type": m.get("meterType"),
            }
            for m in response.get("meters", [])
        ]

    def get_balance(self, account_id: int) -> Dict[str, Any]:
        """Return the daily balance snapshot as a dict."""
        return self._make_request(self.ENDPOINTS["balance"].format(account_id=account_id))

    def get_customer_info(self, account_id: int) -> Dict[str, Any]:
        """Return customer/meter details as a dict."""
        return self._make_request(self.ENDPOINTS["summary"].format(account_id=account_id))

    def get_recharge_history(self, account_id: int) -> List[Dict[str, Any]]:
        """Return recharge history as a list of dicts."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=self.DEFAULT_HISTORY_DAYS)
        params = {
            "dateFrom": start_date.strftime("%Y-%m-%d"),
            "dateTo": end_date.strftime("%Y-%m-%d"),
        }
        response = self._make_request(
            self.ENDPOINTS["transactions"].format(account_id=account_id), params
        )
        return [
            {
                "recharge_date": r.get("rechargeDate"),
                "total_amount": r.get("totalAmount"),
                "vat": r.get("vat"),
                "energy_amount": r.get("energyAmount"),
            }
            for r in response
        ]

    def get_monthly_consumption(
        self, account_id: int, year: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Return one calendar year's monthly consumption as a list of dicts.

        `year` defaults to the current year. The API returns months from
        January up to the last finished month.
        """
        year = year or datetime.now().year
        response = self._make_request(
            self.ENDPOINTS["consumption"].format(account_id=account_id),
            {"year": year},
        )
        return [
            {
                "month": f"{year}-{c.get('monthNumber'):02d}",
                "consumed_taka": c.get("currentYearTaka"),
                "consumed_unit": c.get("currentYearUnit"),
            }
            for c in response.get("months", [])
        ]
