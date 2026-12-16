import pytest
from decimal import Decimal
from pydantic import ValidationError
from ezstorages import schemas
from ezstorages.types import MAX_UNITS


def test_major_unit_conversion() -> None:
    """Preserve sub-cent precision before rounding and enforce the storage limit."""
    rounded_debit, rounded_credit = 100, -101
    assert schemas.Posting.from_amount("Cash", Decimal("-1.005")).amount == rounded_credit
    assert schemas.Posting.from_amount("Cash", Decimal("1.00499999999999999999999999")).amount == rounded_debit
    assert schemas.Posting.from_amount("Cash", Decimal("90000000000000000.004")).amount == MAX_UNITS
    with pytest.raises(ValueError, match="range"):
        schemas.Posting.from_amount("Cash", Decimal("90000000000000000.005"))


@pytest.mark.parametrize("value", [0, True, 1.0, "100", Decimal(100), 9_000_000_000_000_000_001, -9_000_000_000_000_000_001])
def test_postings_require_integer_minor_units_within_storage_range(value: object) -> None:
    """Reject zero, coercion and amounts outside the posting range."""
    with pytest.raises(ValidationError):
        schemas.Posting.model_validate({"account": "Cash", "amount": value})
