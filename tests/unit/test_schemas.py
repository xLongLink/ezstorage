import pytest
from tests import helpers
from datetime import date
from ezstorages.asyncio import Ledger
from sqlalchemy.ext.asyncio import AsyncSession


async def test_inverted_dates_fail_before_database_access() -> None:
    """Reject reversed dates even when no database is bound."""
    ledger = Ledger(AsyncSession())
    with pytest.raises(ValueError, match="start must not exceed end"):
        await ledger.trial_balance(start=date(2026, 1, 2), end=date(2026, 1, 1))


async def test_unbalanced_journal_fails_before_database_access() -> None:
    """Reject an unbalanced request before opening a savepoint or locking the ledger."""
    ledger = Ledger(AsyncSession())
    request = helpers.sale()
    request["postings"] = (("Cash", 1), ("Sales", -2))
    with pytest.raises(ValueError, match="sum exactly to zero"):
        await ledger.post(**request)
