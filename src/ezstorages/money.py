from typing import cast
from decimal import Decimal, InvalidOperation
from ezstorages.exceptions import AccountingError

MAX_UNITS = 9_000_000_000_000_000_000


def decimal(value: Decimal | str | int) -> Decimal:
    """Parse exact finite input without accepting float or bool."""
    if isinstance(value, bool) or not isinstance(value, Decimal | str | int):
        raise AccountingError("Use Decimal, a decimal string, or an integer, never float")
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise AccountingError("Invalid decimal amount") from error
    if not amount.is_finite():
        raise AccountingError("Amount must be finite")
    return amount


def units(value: Decimal | str | int) -> int:
    """Convert to bounded minor units, rejecting any loss of precision."""
    return _bounded(total_units(value))


def _bounded(units: int) -> int:
    if abs(units) > MAX_UNITS:
        raise AccountingError("Amount exceeds the supported range")
    return units


def total_units(value: Decimal | str | int) -> int:
    """Convert exact report totals, which can exceed a single posting's storage range."""
    amount = decimal(value)
    if amount.is_zero():
        return 0
    sign, digits, exponent = amount.as_tuple()
    shift = cast(int, exponent) + 2
    if shift < 0:
        if -shift >= len(digits) or any(digits[shift:]):
            raise AccountingError("Amount has fractional minor units")
        digits = digits[:shift]
        shift = 0
    if len(digits) + shift > 64:
        raise AccountingError("Amount exceeds the supported range")
    return int(Decimal((sign, digits, shift)))


def amount(value: int) -> Decimal:
    """Construct a Decimal without applying the ambient precision context."""
    return Decimal(f"{value:d}e-2")


def posting_amount(units: int) -> Decimal:
    """Check calculated minor units before returning a postable amount."""
    return amount(_bounded(units))
