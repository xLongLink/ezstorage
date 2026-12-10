from typing import cast
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation, localcontext
from blackhole.exceptions import AccountingError

MAX_UNITS = 9_000_000_000_000_000_000


def validate_scale(scale: int) -> None:
    """Reject unsupported or coercion-sensitive monetary precision."""
    if isinstance(scale, bool) or not isinstance(scale, int) or not 0 <= scale <= 9:
        raise AccountingError("Scale must be an integer from 0 to 9")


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


def units(value: Decimal | str | int, scale: int) -> int:
    """Convert to bounded minor units, rejecting any loss of precision."""
    validate_scale(scale)
    amount = decimal(value)
    if amount.copy_abs() > Decimal(MAX_UNITS):
        raise AccountingError("Amount exceeds the supported range")
    sign, digits, exponent = amount.as_tuple()
    exponent = cast(int, exponent)
    coefficient = int("".join(map(str, digits)))
    shift = exponent + scale
    if coefficient == 0:
        return 0
    if shift >= 0:
        if len(digits) + shift > 19:
            raise AccountingError("Amount exceeds the supported range")
        coefficient *= 10**shift
    else:
        if -shift > len(digits):
            raise AccountingError("Amount has fractional minor units")
        coefficient, remainder = divmod(coefficient, 10 ** (-shift))
        if remainder:
            raise AccountingError("Amount has fractional minor units")
    if coefficient > MAX_UNITS:
        raise AccountingError("Amount exceeds the supported range")
    return -coefficient if sign else coefficient


def amount(value: int, scale: int) -> Decimal:
    """Construct a Decimal without applying the ambient precision context."""
    validate_scale(scale)
    return Decimal((int(value < 0), tuple(map(int, str(abs(value)))), -scale))


def quantize(value: Decimal | str | int, scale: int) -> Decimal:
    """Explicitly round half-even; posting itself never rounds."""
    validate_scale(scale)
    parsed = decimal(value)
    if parsed.copy_abs() > Decimal(MAX_UNITS):
        raise AccountingError("Amount exceeds the supported range")
    with localcontext() as context:
        context.prec = max(40, len(parsed.as_tuple().digits) + scale + 1)
        rounded = parsed.quantize(Decimal((0, (1,), -scale)), rounding=ROUND_HALF_EVEN)
    units(rounded, scale)
    return rounded
