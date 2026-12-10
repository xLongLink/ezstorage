import pytest
from uuid import uuid4
from decimal import Decimal, localcontext
from pydantic import ValidationError
from blackhole import money, schemas, exceptions


@pytest.mark.parametrize("value", [1.2, True, "NaN", "Infinity", "-Infinity", "not a number"])
def test_invalid_numeric_inputs(value: object) -> None:
    """Reject floating-point, non-finite, and malformed monetary inputs."""
    with pytest.raises(ValidationError):
        schemas.Posting(account_id=uuid4(), amount=value)


def test_money_ignores_ambient_context_and_rounds_only_explicitly() -> None:
    """Keep bounded units exact and apply half-even rounding only when requested."""
    with localcontext() as context:
        context.prec = 2
        assert money.units("90000000000000000.00", 2) == 9_000_000_000_000_000_000
        assert money.amount(9_000_000_000_000_000_001, 2) == Decimal("90000000000000000.01")
        assert money.quantize("1.005", 2) == Decimal("1.00")
        assert money.quantize("1.015", 2) == Decimal("1.02")
        assert money.quantize("-1.015", 2) == Decimal("-1.02")
        with pytest.raises(exceptions.AccountingError):
            money.units("1.005", 2)
        with pytest.raises(exceptions.AccountingError):
            money.units("90000000000000000.01", 2)


def test_long_decimal_spellings_keep_exact_units_without_large_integer_conversion() -> None:
    """Discard insignificant zeros while rejecting fractional units under low precision."""
    zeros = "0" * 5000
    with localcontext() as context:
        context.prec = 2
        assert money.units("1." + zeros, 2) == 100
        assert money.units("90000000000000000." + zeros, 2) == 9_000_000_000_000_000_000
        assert money.units("-0." + zeros, 9) == 0
        for value in ("1." + zeros + "1", "1e-1000000000000"):
            with pytest.raises(exceptions.AccountingError, match="fractional minor units"):
                money.units(value, 2)


@pytest.mark.parametrize("scale", [-1, 10, True, 2.5])
def test_invalid_scale_is_rejected_by_all_monetary_operations(scale: int) -> None:
    """Reject out-of-range, fractional, and boolean scale values consistently."""
    for operation in (money.units, money.amount, money.quantize):
        with pytest.raises(exceptions.AccountingError):
            operation(1, scale)
