from typing import cast
from decimal import Decimal, InvalidOperation

DecimalInput = Decimal | str | int

MAX_UNITS = 9_000_000_000_000_000_000
_MAX_TOTAL_DIGITS = 64


def decimal(value: DecimalInput) -> Decimal:
    """Parse an exact numeric input.

    Returns:
        A finite decimal without rounding.

    Raises:
        ValueError: Input is a float, boolean, malformed or non-finite value.

    """
    if isinstance(value, bool) or not isinstance(value, DecimalInput):
        msg = "Use Decimal, a decimal string, or an integer, never float"
        # Pydantic wraps ValueError as ValidationError, but propagates TypeError.
        raise ValueError(msg)  # ruff: ignore[type-check-without-type-error]
    try:
        amount = value if isinstance(value, Decimal) else Decimal(value)
    except InvalidOperation as error:
        msg = "Invalid decimal amount"
        raise ValueError(msg) from error
    if not amount.is_finite():
        msg = "Amount must be finite"
        raise ValueError(msg)
    return amount


def units(value: DecimalInput) -> int:
    """Convert a posting amount without rounding.

    Returns:
        Signed minor units within the storage limit.

    """
    return _bounded(total_units(value))


def _bounded(units: int) -> int:
    if abs(units) > MAX_UNITS:
        msg = "Amount exceeds the supported range"
        raise ValueError(msg)
    return units


def total_units(value: DecimalInput) -> int:
    """Convert totals that may exceed a single posting's storage range.

    Returns:
        The exact number of minor units.

    Raises:
        ValueError: The amount is invalid, contains fractional units or exceeds the digit limit.

    """
    amount = decimal(value)
    if amount.is_zero():
        return 0
    sign, digits, exponent = amount.as_tuple()
    shift = cast("int", exponent) + 2
    if shift < 0:
        if any(digits[shift:]):
            msg = "Amount has fractional minor units"
            raise ValueError(msg)
        digits = digits[:shift]
        shift = 0
    if len(digits) + shift > _MAX_TOTAL_DIGITS:
        msg = "Amount exceeds the supported range"
        raise ValueError(msg)
    return int(Decimal((sign, digits, shift)))


def debit_credit(units: int) -> tuple[int, int]:
    """Split a signed movement into its debit and credit sides.

    Returns:
        Nonnegative debit and credit amounts in minor units, in that order.

    """
    return max(units, 0), max(-units, 0)


def amount(value: int) -> Decimal:
    """Convert minor units independently of the ambient precision context.

    Returns:
        A decimal amount with two fractional digits.

    """
    return Decimal(f"{value:d}e-2")


def posting_amount(units: int) -> Decimal:
    """Check calculated minor units against the storage limit.

    Returns:
        The corresponding decimal posting amount.

    """
    return amount(_bounded(units))
