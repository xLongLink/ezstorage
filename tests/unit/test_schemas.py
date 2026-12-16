import pytest
from uuid import uuid4
from tests import helpers
from datetime import date
from ezstorages import schemas
from ezstorages.asyncio import Ledger
from sqlalchemy.ext.asyncio import AsyncSession


def test_numeric_date_is_not_a_timestamp() -> None:
    """Reject numeric dates instead of silently posting to the Unix epoch."""
    with pytest.raises(ValueError, match="date"):
        schemas.Journal.model_validate(
            {
                "id": uuid4(),
                "date": 0,
                "postings": [{"account": "Cash", "amount": 100}, {"account": "Sales", "amount": -100}],
            },
        )


async def test_inverted_dates_fail_before_database_access() -> None:
    """Reject reversed dates even when no database is bound."""
    ledger = Ledger(AsyncSession())
    with pytest.raises(ValueError, match="start must not exceed end"):
        await ledger.balance(start=date(2026, 1, 2), end=date(2026, 1, 1))


async def test_unbalanced_journal_fails_before_database_access() -> None:
    """Reject an unbalanced request before opening a savepoint or locking the ledger."""
    ledger = Ledger(AsyncSession())
    request = helpers.sale()
    request["postings"] = (("Cash", 1), ("Sales", -2))
    with pytest.raises(ValueError, match="sum exactly to zero"):
        await ledger.post(**request)
