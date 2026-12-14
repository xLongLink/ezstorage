from typing import cast
from decimal import Decimal, InvalidOperation

DecimalInput = Decimal | str | int

MAX_UNITS = 9_000_000_000_000_000_000
_MAX_AMOUNT = Decimal(f"{MAX_UNITS}e-2")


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

    Raises:
        ValueError: The amount is invalid, contains fractional minor units or exceeds the storage limit.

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
    if amount.copy_abs() > _MAX_AMOUNT:
        msg = "Amount exceeds the supported range"
        raise ValueError(msg)
    return int(Decimal((sign, digits, shift)))


def amount(value: int) -> Decimal:
    """Convert minor units independently of the ambient precision context.

    Returns:
        A decimal amount with two fractional digits.

    """
    return Decimal(f"{value:d}e-2")
