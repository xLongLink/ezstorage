import pytest
from decimal import Decimal
from pydantic import ValidationError
from ezstorages import schemas


@pytest.mark.parametrize("value", [0, True, 1.0, "100", Decimal(100), 9_000_000_000_000_000_001, -9_000_000_000_000_000_001])
def test_postings_require_integer_minor_units_within_storage_range(value: object) -> None:
    """Reject zero, coercion and amounts outside the posting range."""
    with pytest.raises(ValidationError):
        schemas.Posting.model_validate({"account": "Cash", "amount": value})
