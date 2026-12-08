# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python CLI tool for interacting with Dhaka Electric Supply Company Limited (DESCO) prepaid electricity account APIs. It logs in with the DESCO portal username (mobile number) and password, then provides read-only access to the login's accounts, balance, customer information, monthly consumption, and recharge history through a command-line interface.

## Architecture

### Core Components

**desco/desco.py** - API engine
- `DescoPrepaid(username, password)` handles all HTTP communication, **no file/env I/O**
- Safe to instantiate per-request in FastAPI/Django
- Base URL: `https://prepaid.desco.org.bd`
- **Login required**: `login()` does `GET /login` (sets the `XSRF-TOKEN` cookie), then `POST /api/auth/login` with `{"username","password"}` and the token echoed in the `X-XSRF-TOKEN` header. That sets the `DESCO_SESSION` cookie (12h). Login happens lazily on the first call; a 401 triggers one re-login and retry. Cookies live only in the `requests.Session`
- Bad credentials raise `DescoAuthError`
- TLS is verified (the new portal's certificate is valid); `urllib3` is no longer used or a dependency
- One login can own several meters. `get_accounts()` lists them; every other method takes the internal `account_id` from that list (e.g. `12345`), **not** the printed account number
- Type hints throughout using `typing` module
- Methods return plain JSON-serializable **dicts** (`get_balance`, `get_customer_info`) or **lists of dicts** (`get_accounts`, `get_recharge_history`, `get_monthly_consumption`); the CLI handles table formatting

**desco/main.py** - CLI Layer
- Click-based CLI using decorator pattern (`@app.command(name="...")`)
- Every command takes `--username/-u` and `--password/-p` (env `DESCO_USERNAME` / `DESCO_PASSWORD`; password is prompted if missing)
- Account commands take optional `--accountno/-a` (the printed account number, STRING). `_resolve_account()` maps it to the internal `account_id` via `get_accounts()`; if omitted and the login owns exactly one account, that one is used
- Error handling through `handle_api_error` decorator wrapper
- Entry point: `app()` function mapped to `desco-cli` in pyproject.toml
- Uses tabulate for formatted output display; `_kv_table` skips nested values (e.g. balance `consumerMessages`)

**desco/__init__.py** - Package Entry Point
- Exports `DescoPrepaid` and `DescoAuthError` for programmatic use
- Version controlled by GitHub Actions during release (format: `2.{run_number}.0`)

### API Design Pattern

All API methods follow this pattern:
1. Format the endpoint path with `account_id`
2. Add method-specific params (date range / year)
3. Call `_make_request(endpoint, params)` (logs in if needed)
4. Responses are bare JSON (no `data` wrapper)
5. Return formatted data structure

### Date Range Handling

- `get_recharge_history`: `DEFAULT_HISTORY_DAYS = 335` (~11 months), `dateFrom`/`dateTo` as `"%Y-%m-%d"`
- `get_monthly_consumption(account_id, year=None)`: one calendar year per call (default current year); the API returns January up to the last finished month

### API Endpoints

```python
ENDPOINTS = {
    "login_page": "/login",
    "login": "/api/auth/login",
    "accounts": "/api/accounts/realtime-balance",   # used only to list accounts
    "summary": "/api/accounts/{account_id}/summary",
    "balance": "/api/accounts/{account_id}/balance",
    "transactions": "/api/accounts/{account_id}/transactions",
    "consumption": "/api/accounts/{account_id}/consumption-comparison",
}
```

The old unauthenticated `/api/tkdes/customer/*` endpoints (`getCustomerInfo`, `getBalance`, `getRechargeHistory`, `getCustomerMonthlyConsumption`) now return 401 `AUTHENTICATION_REQUIRED`.

### Realtime balance: deliberately not supported

`GET /api/accounts/realtime-balance` also reports realtime-balance availability per meter (`status`, `attemptsToday`, `remainingAttempts`, max 3/day). The client uses that response **only to list accounts**. Fetching a realtime balance is intentionally not implemented; `get_balance` returns the daily snapshot (`/balance`). Do not add realtime-balance support unless asked.

## Development Commands

### Setup
```bash
# Install in development mode
pip install -e .

# Or create virtual environment first
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -e .
```

### Testing the CLI
```bash
export DESCO_USERNAME=01XXXXXXXXX DESCO_PASSWORD='...'

desco-cli get-accounts
desco-cli get-balance -a 987654321
desco-cli get-customer-info -a 987654321
desco-cli get-recharge-history -a 987654321
desco-cli get-monthly-consumption -a 987654321 -y 2025
```

### Building
```bash
# Build distribution packages
python -m pip install build
python -m build

# Output: dist/*.whl and dist/*.tar.gz
```

## Version Management

- Version is defined in `desco/__init__.py` as `__version__ = "2.0.0"`
- GitHub Actions workflow (`.github/workflows/pypi.yml`) auto-updates version on push to main
- Version format: `2.{github.run_number}.0` (major 2 = login-based API)
- Workflow uses sed to replace version string: `sed -i "s/__version__ = \".*\"/__version__ = \"$VERSION\"/" desco/__init__.py`

## Publishing

Automated via GitHub Actions on push to main:
1. Version number updated automatically
2. Build artifacts created with `python -m build`
3. Published to PyPI using trusted publisher with OIDC token

Manual workflow dispatch also available via GitHub Actions UI.

## API Response Structures

### Accounts Response
Returns `List[Dict]` with normalized snake_case keys:
- `account_id, account_no, meter_no, meter_type` (from `meters[]`; realtime-balance fields dropped)

### Balance Response
Returns the response dict as-is (API-native keys, daily snapshot):
- accountNo, meterNo, balance, meterType, currency, balanceSnapshotAt, timestampSource, timestampAvailable, stale, consumerMessages, currentMonthConsumedTaka, readingTime

### Customer Info Response
Returns the `/summary` response dict as-is (API-native keys):
- accountId, accountNo, meterNo, customerName, installationAddress, feederName, sdName, phaseType, sanctionLoad, tariffSolution, registerDate, installationDate

### Recharge History Response
Returns `List[Dict]` with normalized snake_case keys:
- `recharge_date, total_amount, vat, energy_amount`

### Monthly Consumption Response
Returns `List[Dict]` with normalized snake_case keys:
- `month` (`YYYY-MM`), `consumed_taka` (`currentYearTaka`), `consumed_unit` (`currentYearUnit`). `maximum_demand` no longer exists in the API

## CLI Design Pattern

Commands using `@app.command(name="...")` decorator pattern (different from bpdb's `app.add_command()` pattern):
1. Click decorators `@auth_options` and `@account_option` add credentials and `--accountno`
2. `@handle_api_error` decorator catches exceptions and exits with error code 1
3. Print status message with emoji
4. Instantiate `DescoPrepaid(username, password)` and resolve the account id
5. Call API method
6. Format output with tabulate

## Important Notes

- This is part of a multi-repository project with sibling repositories: `python-bpdb` and `python-nesco` (similar utility tools for other Bangladesh power companies)
- All three repositories share similar CLI structure but different API integration patterns
- Username/password login with an in-memory session; no token storage on disk
- TLS verified (no `verify=False`)
- Type hints included for better IDE support
- Account number treated as STRING in CLI (not INT like nesco); internal `account_id` is an int
- Realtime balance is intentionally not supported (see above)
