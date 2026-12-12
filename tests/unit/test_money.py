import pytest
from uuid import uuid4
from decimal import Decimal, localcontext
from pydantic import ValidationError
from ezstorages import money, schemas, exceptions


@pytest.mark.parametrize("value", [1.2, True, "NaN", "Infinity", "-Infinity", "not a number"])
def test_invalid_numeric_inputs(value: object) -> None:
    """Reject floating-point, non-finite, and malformed monetary inputs."""
    with pytest.raises(ValidationError):
        schemas.Posting(account_id=uuid4(), amount=value)


def test_money_conversion_ignores_ambient_context() -> None:
    """Keep bounded units exact without accepting fractional minor units."""
    with localcontext() as context:
        context.prec = 2
        assert money.units("90000000000000000.00") == 9_000_000_000_000_000_000
        assert money.amount(9_000_000_000_000_000_001) == Decimal("90000000000000000.01")
        with pytest.raises(exceptions.AccountingError):
            money.units("1.005")
        with pytest.raises(exceptions.AccountingError):
            money.units("90000000000000000.01")


def test_long_decimal_spellings_keep_exact_units_without_large_integer_conversion() -> None:
    """Discard insignificant zeros while rejecting fractional units under low precision."""
    zeros = "0" * 5000
    with localcontext() as context:
        context.prec = 2
        assert money.units("1." + zeros) == 100
        assert money.units("90000000000000000." + zeros) == 9_000_000_000_000_000_000
        assert money.units("-0." + zeros) == 0
        for value in ("1." + zeros + "1", "1e-1000000000000"):
            with pytest.raises(exceptions.AccountingError, match="fractional minor units"):
                money.units(value)
        for value in ("1e1000000000000", "-1e1000000000000"):
            with pytest.raises(exceptions.AccountingError, match="supported range"):
                money.units(value)
