"""
Desco Prepaid Python Client

A Python package for interacting with Dhaka Electric Supply Company Limited (DESCO)
prepaid electricity account API endpoints.

Example:
    >>> from desco import DescoPrepaid
    >>> client = DescoPrepaid("01XXXXXXXXX", "password")
    >>> account_id = client.get_accounts()[0]["account_id"]
    >>> balance = client.get_balance(account_id)
    >>> print(balance)
"""

from .desco import DescoPrepaid, DescoAuthError

# Version will be updated by GitHub Actions during release
__version__ = "2.0.0"
__author__ = "Md Minhazul Haque"
__email__ = "mdminhazulhaque@gmail.com"

__all__ = ["DescoPrepaid", "DescoAuthError"]