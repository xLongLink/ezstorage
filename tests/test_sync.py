import pytest
import ezstorage.asyncio
from uuid import uuid4
from decimal import Decimal
from pathlib import Path
from datetime import date
from ezstorage import Accounting, run, models, schemas, exceptions
from sqlalchemy.ext.asyncio import AsyncSession


def _deposit(books: Accounting) -> schemas.Entry:
    books.create_ledger(currency="CHF")
    bank = books.create_account(code="bank", kind="cash")
    capital = books.create_account(code="capital", kind="equity")
    entry = books.transfer(
        debit=bank,
        credit=capital,
        amount="1000.00",
        date=date(2026, 1, 1),
        key="deposit",
        description="Owner deposit",
    )
    assert books.balance(bank) == Decimal("1000.00")
    return entry


def test_sync_transaction_boundaries(tmp_path: Path) -> None:
    """Persist a successful callback and discard all changes from a failed one."""
    url = f"sqlite+aiosqlite:///{tmp_path / 'books.db'}"
    ledger_id = uuid4()
    entry = run(url, ledger_id, _deposit, actor="owner", create_tables=True)

    def correct(books: Accounting) -> None:
        books.reverse(entry.id, date=entry.date, key="correction", description="Duplicate deposit")
        assert all(balance.net == 0 for balance in books.trial_balance())
        books.close_period(date(2026, 2, 1), entry.date)

    with pytest.raises(exceptions.AccountingError):
        run(url, ledger_id, correct, actor="owner")
    assert run(url, ledger_id, lambda books: books.journal(), actor="owner") == (entry,)


async def test_sync_callback_shares_host_transaction(session: AsyncSession) -> None:
    """Read blocking writes asynchronously and roll them back from the host."""
    accounting = ezstorage.asyncio.Accounting(session, uuid4(), actor="owner")
    async with session.begin_nested() as savepoint:
        entry = await ezstorage.asyncio.apply(accounting, _deposit)
        assert await accounting.journal() == (entry,)
        await savepoint.rollback()
    assert await session.get(models.Ledger, accounting.ledger_id) is None
