# 🔌 Desco Prepaid CLI

[![PyPI version](https://badge.fury.io/py/desco.svg)](https://badge.fury.io/py/desco)
[![Python Versions](https://img.shields.io/pypi/pyversions/desco.svg)](https://pypi.org/project/desco/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Downloads](https://pepy.tech/badge/desco)](https://pepy.tech/project/desco)

A Python CLI tool to collect information about **Dhaka Electric Supply Company Limited (DESCO)** prepaid electricity accounts. Log in with your DESCO prepaid portal account and get balance, consumption data, customer information, and recharge history directly from your terminal.

## ✨ Features

- 🔑 **Login & Multiple Accounts**: Sign in with your portal username and password, and list every meter your login owns
- 💰 **Balance Check**: Get the daily balance snapshot and this month's consumption
- 👤 **Customer Info**: Retrieve detailed customer and meter information  
- 📊 **Monthly Consumption**: View monthly usage for any calendar year
- 🔄 **Recharge History**: Track your payment and recharge records
- 🚀 **Fast & Lightweight**: Built with Python and designed for speed
- 🔒 **Secure**: Direct API integration with DESCO's official endpoints

## 📦 Installation

### From PyPI (Recommended)
```bash
pip install desco
```

### From Source
```bash
git clone https://github.com/mdminhazulhaque/python-desco.git
cd python-desco
pip install -e .
```

## 🚀 Quick Start

DESCO's API now requires a login. Use the same username (mobile number) and password as the [DESCO prepaid portal](https://prepaid.desco.org.bd). Pass them with `-u`/`-p`, or set them once as environment variables:

```bash
export DESCO_USERNAME=01XXXXXXXXX
export DESCO_PASSWORD='your-password'

# List the accounts your login owns
desco-cli get-accounts

# Check balance
desco-cli get-balance -a YOUR_ACCOUNT_NUMBER
```

`-a` takes the account number printed on your meter card. If your login owns only one account, you can leave it out.

> **Note:** Realtime balance is intentionally not supported. `get-balance` shows DESCO's daily balance snapshot, so a recharge made after the snapshot shows up in the next day's balance.

## 📖 Usage

```
Usage: desco-cli [OPTIONS] COMMAND [ARGS]...

Options:
  --version  Show the version and exit.
  --help     Show this message and exit.

Commands:
  get-accounts             List the accounts (meters) this login owns.
  get-balance              Get the daily balance snapshot and this...
  get-customer-info        Get detailed customer and meter information.
  get-monthly-consumption  Get monthly consumption for one calendar year.
  get-recharge-history     Get recharge and payment history for the account.
```

Every command accepts:

| Option | Env variable | Description |
|---|---|---|
| `-u, --username` | `DESCO_USERNAME` | Portal username (mobile number) |
| `-p, --password` | `DESCO_PASSWORD` | Portal password (prompted if not given) |
| `-a, --accountno` | | Account number (optional if the login owns only one) |

`get-monthly-consumption` also takes `-y, --year` (default: current year).

## 💡 Examples

### 🔑 List Accounts

```bash
$ desco-cli get-accounts
```

**Sample Output:**
```
  account_id    account_no      meter_no  meter_type
------------  ------------  ------------  ------------
       12345     987654321  667788990011  TKDES
```

### 💰 Check Balance

```bash
$ desco-cli get-balance -a 987654321
```

**Sample Output:**
```
------------------------  ----------------------
accountNo                 987654321
meterNo                   667788990011
balance                   1384.35
meterType                 TKDES
currency                  BDT
balanceSnapshotAt         2026-12-08T00:00+06:00
timestampSource           UPSTREAM
timestampAvailable        True
stale                     False
currentMonthConsumedTaka  471.26
readingTime               2026-12-08 00:00:00
------------------------  ----------------------
```

### 👤 Get Customer Information

```bash
$ desco-cli get-customer-info -a 987654321
```

**Sample Output:**
```
-------------------  --------------------------
accountId            12345
accountNo            987654321
meterNo              667788990011
customerName         MR. JOHN DOE
installationAddress  H-42, R-7, SEC-13, UTTARA
feederName           Sector 11
sdName               Turag
phaseType            Single Phase Meter
sanctionLoad         6
tariffSolution       Category-A: Residential
registerDate         2019-06-23 00:00:00
installationDate     2019-06-23 00:00:00
-------------------  --------------------------
```

### 🔄 Get Recharge History

Shows the last ~11 months:

```bash
$ desco-cli get-recharge-history -a 987654321
```

**Sample Output:**
```
recharge_date          total_amount     vat    energy_amount
-------------------  --------------  ------  ---------------
2026-10-03 13:50:21            2000   95.24          1923.81
2026-09-27 11:27:28            1000   47.62           521.1
2026-08-26 01:38:35            3000  142.86          2665.31
```

### 📊 Get Monthly Consumption

One calendar year, January up to the last finished month:

```bash
$ desco-cli get-monthly-consumption -a 987654321 -y 2026
```

**Sample Output:**
```
month      consumed_taka    consumed_unit
-------  ---------------  ---------------
2026-01          1260.25          238.501
2026-02          1292.47          243.864
2026-03          2222.68          393.6
```

### 🐍 Use as a Library

```python
from desco import DescoPrepaid

client = DescoPrepaid("01XXXXXXXXX", "your-password")
for account in client.get_accounts():
    print(account["account_no"], client.get_balance(account["account_id"])["balance"])
```

Methods other than `get_accounts()` take the internal `account_id` from `get_accounts()`, not the printed account number. A wrong username or password raises `desco.DescoAuthError`.

## 🛠️ Development

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setting up for Development

1. Clone the repository:
```bash
git clone https://github.com/mdminhazulhaque/python-desco.git
cd python-desco
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install in development mode:
```bash
pip install -e .
```

### Dependencies

- `requests` - HTTP library for API calls
- `click` - Command line interface framework
- `tabulate` - Pretty-print tabular data

### Upgrading from 1.x

Version 2 follows DESCO's move to a login-based API; the old account-number-only endpoints now return 401. Commands now need a username and password, `get_*` methods take an `account_id`, and monthly consumption no longer has `maximum_demand`.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This is an independent, unofficial tool and is not affiliated with, endorsed by, or connected to the Dhaka Electric Supply Company (DESCO).

Every piece of information this tool retrieves is **already publicly available** to any consumer through the official customer portal and mobile app. This project does **not** reverse engineer, bypass, or circumvent anything — it simply accesses the same publicly accessible consumer information programmatically and presents it in a convenient format.

Please only look up accounts you are authorized to access. Use at your own discretion; the authors are not responsible for any issues that may arise from using this tool.