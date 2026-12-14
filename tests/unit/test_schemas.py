import pytest
from uuid import uuid4
from tests import helpers
from datetime import date
from pydantic import ValidationError
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.parametrize("actor", ["", " \t\n", "a" * 256])
def test_invalid_actor_identity(actor: str) -> None:
    """Reject empty, whitespace-only, and oversized audit identities."""
    with pytest.raises(ValidationError):
        Accounting(AsyncSession(), actor=actor)


async def test_inverted_dates_fail_before_database_access() -> None:
    """Reject reversed dates even when no database is bound."""
    books = Accounting(AsyncSession(), actor="owner")
    with pytest.raises(ValueError, match="start must not exceed end"):
        await books.trial_balance(start=date(2026, 1, 2), end=date(2026, 1, 1))


async def test_unbalanced_journal_fails_before_database_access() -> None:
    """Reject an unbalanced request before opening a savepoint or locking the ledger."""
    books = Accounting(AsyncSession(), actor="owner")
    request = helpers.sale({"Cash": uuid4(), "Sales": uuid4()})
    unbalanced = request.model_copy(update={"postings": request.postings[:1] * 2})
    with pytest.raises(ValueError, match="sum exactly to zero"):
        await books.post(unbalanced)
