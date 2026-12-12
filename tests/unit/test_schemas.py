import pytest
from uuid import uuid4
from datetime import date
from pydantic import ValidationError
from ezstorages import Accounting, schemas
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.parametrize("actor", ["", " \t\n", "a" * 256])
def test_invalid_actor_identity(actor: str) -> None:
    """Reject empty, whitespace-only, and oversized audit identities."""
    with pytest.raises(ValueError, match="Actor must contain"):
        Accounting(AsyncSession(), uuid4(), actor=actor)


def test_report_range_rejects_inversion_but_includes_equal_dates() -> None:
    """Reject reversed dates while allowing a report for one inclusive day."""
    with pytest.raises(ValidationError):
        schemas.ReportFilter(start=date(2026, 1, 2), end=date(2026, 1, 1))
    filters = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 1))
    assert filters.start == filters.end == date(2026, 1, 1)
