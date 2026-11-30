"""Helpers for handling money safely.

Money is stored as `Decimal`, never `float`. A float can't store 0.1 exactly:
    >>> 0.1 + 0.2
    0.30000000000000004
A Decimal can, so cents never go missing.
"""

from decimal import Decimal, InvalidOperation

from bank.exceptions import InvalidAmountError

CENT = Decimal("0.01")

# Anything a caller may pass in as an amount.
AmountLike = int | float | str | Decimal


def to_money(value: AmountLike) -> Decimal:
    """Turn a number or a string into an exact amount with at most 2 decimal places."""
    if isinstance(value, bool):  # True is an int in Python, so it would quietly become 1
        raise InvalidAmountError(f"{value!r} is not a valid amount")
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        raise InvalidAmountError(f"{value!r} is not a valid amount") from None
    if not amount.is_finite():  # rejects "NaN" and "Infinity"
        raise InvalidAmountError(f"{value!r} is not a valid amount")
    if amount != amount.quantize(CENT):
        # We refuse to round silently: 10.005 might be a typing mistake.
        raise InvalidAmountError(f"{value!r} has more than 2 decimal places")
    return amount.quantize(CENT)


def positive_money(value: AmountLike) -> Decimal:
    """Like `to_money`, but the amount must also be greater than zero."""
    amount = to_money(value)
    if amount <= 0:
        raise InvalidAmountError("amount must be greater than zero")
    return amount


def format_money(amount: Decimal) -> str:
    """1234.5 -> '$1,234.50' and -50 -> '-$50.00'."""
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"
