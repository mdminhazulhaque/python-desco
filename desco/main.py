#!/usr/bin/env python3
"""
Desco Prepaid CLI

Command-line interface for DESCO prepaid electricity accounts. The core
`DescoPrepaid` engine returns plain dicts; this CLI renders them as tables.
"""

import sys
import functools

import click
import requests
from tabulate import tabulate

from .desco import DescoPrepaid, DescoAuthError
from . import __version__


def handle_api_error(func):
    """Decorator to handle API errors gracefully."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except DescoAuthError as e:
            click.echo(f"❌ {e}", err=True)
            sys.exit(1)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            click.echo(
                f"❌ Could not reach the DESCO API.\n"
                "   The service may be down or temporarily unreachable from your network. "
                "Please try again later.",
                err=True,
            )
            sys.exit(1)
        except Exception as e:
            click.echo(f"❌ Error: {str(e)}", err=True)
            sys.exit(1)
    return wrapper


def _kv_table(data: dict):
    # Skip nested values (e.g. consumerMessages) that do not fit a table cell.
    return [
        [k, "" if v is None else v]
        for k, v in data.items()
        if not isinstance(v, (dict, list))
    ]


def auth_options(func):
    """Add --username/--password (or DESCO_USERNAME/DESCO_PASSWORD) to a command."""
    func = click.option(
        "--password", "-p", envvar="DESCO_PASSWORD", required=True,
        prompt=True, hide_input=True, help="DESCO portal password [env: DESCO_PASSWORD]",
    )(func)
    func = click.option(
        "--username", "-u", envvar="DESCO_USERNAME", required=True,
        help="DESCO portal username (mobile number) [env: DESCO_USERNAME]",
    )(func)
    return func


def account_option(func):
    return click.option(
        "--accountno", "-a", type=click.STRING, default=None,
        help="DESCO prepaid account number (optional if the login owns only one)",
    )(func)


def _resolve_account(client: DescoPrepaid, accountno):
    """Map a printed account number to the API's internal account id."""
    accounts = client.get_accounts()
    if accountno is None:
        if len(accounts) == 1:
            return accounts[0]["account_id"]
        numbers = ", ".join(a["account_no"] for a in accounts) or "none"
        raise click.UsageError(f"This login owns several accounts ({numbers}); pass one with -a.")
    for a in accounts:
        if a["account_no"] == str(accountno):
            return a["account_id"]
    raise click.UsageError(f"Account {accountno} does not belong to this login.")


@click.group()
@click.version_option(version=__version__, prog_name="desco-cli")
def app():
    """
    🔌 Desco Prepaid CLI

    A command-line tool for managing DESCO prepaid electricity accounts.
    Get balance, consumption data, customer information, and recharge history.
    """
    pass


@app.command(name="get-accounts")
@auth_options
@handle_api_error
def get_accounts(username, password):
    """List the accounts (meters) this login owns."""
    click.echo("🔑 Fetching accounts...")
    data = DescoPrepaid(username, password).get_accounts()
    if data:
        click.echo("\n🏠 Accounts:")
        click.echo(tabulate(data, headers="keys", tablefmt="simple"))
    else:
        click.echo("⚠️  No accounts found for this login.")


@app.command(name="get-balance")
@auth_options
@account_option
@handle_api_error
def get_balance(username, password, accountno):
    """Get the daily balance snapshot and this month's consumption."""
    click.echo("💰 Fetching account balance...")
    client = DescoPrepaid(username, password)
    data = client.get_balance(_resolve_account(client, accountno))
    if data:
        click.echo("\n📊 Account Balance & Consumption:")
        click.echo(tabulate(_kv_table(data), tablefmt="simple"))
    else:
        click.echo("⚠️  No balance data found for this account.")


@app.command(name="get-customer-info")
@auth_options
@account_option
@handle_api_error
def get_customer_info(username, password, accountno):
    """Get detailed customer and meter information."""
    click.echo("👤 Fetching customer information...")
    client = DescoPrepaid(username, password)
    data = client.get_customer_info(_resolve_account(client, accountno))
    if data:
        click.echo("\n📋 Customer Information:")
        click.echo(tabulate(_kv_table(data), tablefmt="simple"))
    else:
        click.echo("⚠️  No customer data found for this account.")


@app.command(name="get-recharge-history")
@auth_options
@account_option
@handle_api_error
def get_recharge_history(username, password, accountno):
    """Get recharge and payment history for the account."""
    click.echo("🔄 Fetching recharge history...")
    client = DescoPrepaid(username, password)
    data = client.get_recharge_history(_resolve_account(client, accountno))
    if data:
        click.echo("\n💳 Recharge History:")
        click.echo(tabulate(data, headers="keys", tablefmt="simple"))
    else:
        click.echo("⚠️  No recharge history found for this account.")


@app.command(name="get-monthly-consumption")
@auth_options
@account_option
@click.option("--year", "-y", type=int, default=None, help="Calendar year (default: current year)")
@handle_api_error
def get_monthly_consumption(username, password, accountno, year):
    """Get monthly consumption for one calendar year."""
    click.echo("📊 Fetching monthly consumption data...")
    client = DescoPrepaid(username, password)
    data = client.get_monthly_consumption(_resolve_account(client, accountno), year)
    if data:
        click.echo("\n⚡ Monthly Consumption History:")
        click.echo(tabulate(data, headers="keys", tablefmt="simple"))
    else:
        click.echo("⚠️  No consumption data found for this account.")


if __name__ == "__main__":
    app()
