import pytest
from tests import helpers
from datetime import date
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession


async def test_inverted_dates_fail_before_database_access() -> None:
    """Reject reversed dates even when no database is bound."""
    books = Accounting(AsyncSession())
    with pytest.raises(ValueError, match="start must not exceed end"):
        await books.trial_balance(start=date(2026, 1, 2), end=date(2026, 1, 1))


async def test_unbalanced_journal_fails_before_database_access() -> None:
    """Reject an unbalanced request before opening a savepoint or locking the ledger."""
    books = Accounting(AsyncSession())
    request = helpers.sale()
    unbalanced = request.model_copy(update={"postings": request.postings[:1] * 2})
    with pytest.raises(ValueError, match="sum exactly to zero"):
        await books.post(unbalanced)
