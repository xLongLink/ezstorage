from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation, localcontext

from blackhole.exceptions import InvalidAmount

MAX_UNITS = 9_000_000_000_000_000_000


def decimal(value: Decimal | str | int) -> Decimal:
    """Parse exact finite input without accepting float or bool."""
    if isinstance(value, bool) or not isinstance(value, Decimal | str | int):
        raise InvalidAmount("Use Decimal, a decimal string, or an integer, never float")
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise InvalidAmount("Invalid decimal amount") from error
    if not amount.is_finite():
        raise InvalidAmount("Amount must be finite")
    return amount


def units(value: Decimal | str | int, scale: int, *, bounded: bool = True) -> int:
    """Convert to bounded minor units, rejecting any loss of precision."""
    if isinstance(scale, bool) or not isinstance(scale, int) or not 0 <= scale <= 9:
        raise InvalidAmount("Scale must be an integer from 0 to 9")
    amount = decimal(value)
    if bounded and amount.copy_abs() > Decimal(MAX_UNITS):
        raise InvalidAmount("Amount exceeds the supported range")
    sign, digits, exponent = amount.as_tuple()
    assert isinstance(exponent, int)
    coefficient = int("".join(map(str, digits)))
    shift = exponent + scale
    if coefficient == 0:
        return 0
    if shift >= 0:
        if bounded and len(digits) + shift > 19:
            raise InvalidAmount("Amount exceeds the supported range")
        coefficient *= 10**shift
    else:
        if -shift > len(digits):
            raise InvalidAmount("Amount has fractional minor units")
        coefficient, remainder = divmod(coefficient, 10 ** (-shift))
        if remainder:
            raise InvalidAmount("Amount has fractional minor units")
    if bounded and coefficient > MAX_UNITS:
        raise InvalidAmount("Amount exceeds the supported range")
    return -coefficient if sign else coefficient


def amount(value: int, scale: int) -> Decimal:
    """Construct a Decimal without applying the ambient precision context."""
    return Decimal((int(value < 0), tuple(map(int, str(abs(value)))), -scale))


def quantize(value: Decimal | str | int, scale: int) -> Decimal:
    """Explicitly round half-even; posting itself never rounds."""
    parsed = decimal(value)
    if not 0 <= scale <= 9:
        raise InvalidAmount("Scale must be from 0 to 9")
    if parsed.copy_abs() > Decimal(MAX_UNITS):
        raise InvalidAmount("Amount exceeds the supported range")
    with localcontext() as context:
        context.prec = max(40, len(parsed.as_tuple().digits) + scale + 1)
        rounded = parsed.quantize(Decimal((0, (1,), -scale)), rounding=ROUND_HALF_EVEN)
    units(rounded, scale)
    return rounded
