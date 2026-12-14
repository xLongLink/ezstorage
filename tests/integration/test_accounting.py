import pytest
import asyncio
from uuid import uuid4
from tests import helpers
from decimal import Decimal
from datetime import date
from sqlmodel import SQLModel
from ezstorages import models, sqlite
from sqlalchemy import Insert, func, event, select
from sqlalchemy.util import await_only
from ezstorages.asyncio import Ledger
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

END = date(2026, 12, 31)


async def test_accounting_with_autoflush_disabled(engine: AsyncEngine) -> None:
    """Persist complete journals without relying on session autoflush."""
    async with AsyncSession(engine, autoflush=False) as session, session.begin():
        ledger = Ledger(session)
        request = helpers.sale()
        entry = await ledger.post(**request)
        assert await ledger.journal(end=END) == (entry,)
        assert await ledger.post(**request) == entry
        cash, sales = await ledger.trial_balance(end=END)
        assert cash.debit == sales.credit == request["postings"][0][1]
        assert cash.credit == sales.debit == 0
    async with AsyncSession(engine, autoflush=False) as session, session.begin():
        ledger = Ledger(session)
        assert await ledger.journal(end=END) == (entry,)
        assert await ledger.post(**request) == entry


async def test_reads_and_writes_require_a_host_transaction(engine: AsyncEngine) -> None:
    """Reject calls before autobegin and preserve the previously committed journal."""
    async with AsyncSession(engine) as session:
        async with session.begin():
            ledger = Ledger(session)
            original = await ledger.post(**helpers.sale())
        for report in (ledger.journal, ledger.trial_balance):
            with pytest.raises(ValueError, match="Begin a host transaction"):
                await report(end=END)
            assert not session.in_transaction()
        with pytest.raises(ValueError, match="Begin a host transaction"):
            await ledger.post(**helpers.sale())
        assert not session.in_transaction()
        async with session.begin():
            assert await ledger.journal(end=END) == (original,)


async def test_cancelled_post_rolls_back_its_inserted_header(session: AsyncSession) -> None:
    """Cancel between header and lines without losing earlier writes or the event ID."""
    ledger = Ledger(session)
    original = await ledger.post(**helpers.sale())
    inserted = asyncio.Event()
    blocked = asyncio.Event()
    connection = (await session.connection()).sync_connection

    def pause_after_header(_connection: object, statement: object, *_args: object) -> None:
        if isinstance(statement, Insert) and statement.table.name == models.Entry.__tablename__:
            inserted.set()
            await_only(blocked.wait())

    request = helpers.sale()
    event.listen(connection, "after_execute", pause_after_header)
    task = asyncio.create_task(ledger.post(**request))
    try:
        await asyncio.wait_for(inserted.wait(), timeout=5)
    finally:
        event.remove(connection, "after_execute", pause_after_header)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert session.in_transaction()
    assert await ledger.journal(end=END) == (original,)
    assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
    recovered = await ledger.post(**request)
    assert {entry.id for entry in await ledger.journal(end=END)} == {original.id, recovered.id}


async def test_journal_balances_dates_and_corrections(session: AsyncSession) -> None:
    """Read complete journals, filter inclusive dates, and post a correcting journal."""
    ledger = Ledger(session)
    request = helpers.sale(amount=10_000)
    original = await ledger.post(**request)
    assert original == (await ledger.journal(end=END))[0]
    later = await ledger.post(**(helpers.sale(amount=2_500) | {"date": date(2026, 2, 1)}))
    assert await ledger.journal(start=later.date, end=later.date) == (later,)
    assert await ledger.journal(end=date(2026, 1, 31)) == (original,)
    trial = await ledger.trial_balance(start=later.date, end=later.date)
    cash, sales = trial
    assert (cash.debit, cash.credit, cash.net) == (2500, 0, 2500)
    assert (sales.debit, sales.credit, sales.net) == (0, 2500, -2500)
    assert await ledger.balance(cash.account, start=later.date) == Decimal("25.00")
    before = date(2025, 12, 31)
    assert await ledger.journal(end=before) == ()
    assert await ledger.trial_balance(end=before) == ()
    assert str(await ledger.balance("Bank")) == "0.00"
    correction = helpers.sale(amount=-10_000)
    correction.update(date=date(2026, 3, 1), description="Correct sale")
    corrected = await ledger.post(**correction)
    assert await ledger.post(**correction) == corrected
    cash_row = next(row for row in await ledger.trial_balance(end=END) if row.account == "Cash")
    assert (cash_row.debit, cash_row.credit, cash_row.net) == (12500, 10000, 2500)
    assert (await ledger.journal(end=END))[0] == original


async def test_rejections_and_retries_preserve_the_transaction(session: AsyncSession) -> None:
    """Retain exact retries and earlier writes after validation or idempotency failures."""
    ledger = Ledger(session)
    request = helpers.sale(amount=1_234)
    original = await ledger.post(**request)
    assert original.postings[0].amount == request["postings"][0][1]
    assert await ledger.post(**helpers.sale(request["id"], amount=1_234)) == original
    for changes in (
        {"description": "Changed"},
        {"date": date(2026, 2, 1)},
        {"postings": tuple(reversed(request["postings"]))},
        {"postings": helpers.sale(amount=2_468)["postings"]},
    ):
        with pytest.raises(ValueError, match="Entry ID"):
            await ledger.post(**(request | changes))
    postings = (("Cash", 1), ("Sales", -2))
    with pytest.raises(ValueError, match="sum exactly to zero"):
        await ledger.post(**(request | {"id": uuid4(), "postings": postings}))
    assert await ledger.post(**request) == original
    assert await ledger.journal(end=END) == (original,)
    await ledger.post(**(request | {"id": uuid4(), "date": date(1900, 1, 1)}))
    assert next(row.debit for row in await ledger.trial_balance(end=END) if row.account == "Cash") == 2 * request["postings"][0][1]


async def test_repeated_accounts_keep_journal_order_and_gross_movements(session: AsyncSession) -> None:
    """Keep individual posting order while aggregating both signs for the same account."""
    ledger = Ledger(session)
    bank = "Bank"
    request = helpers.Sale(
        id=uuid4(),
        date=date(2026, 1, 1),
        description="Split settlement",
        postings=(
            ("Cash", 10_000),
            ("Sales", -6_000),
            ("Cash", -1_000),
            (bank, -3_000),
        ),
    )
    entry = await ledger.post(**request)
    assert [(p.account, p.amount) for p in entry.postings] == list(request["postings"])
    assert await ledger.journal(end=END) == (entry,)
    balances = {row.account: row for row in await ledger.trial_balance(end=END)}
    cash = balances["Cash"]
    sales = balances["Sales"]
    bank_balance = balances[bank]
    assert (cash.debit, cash.credit, cash.net) == (10000, 1000, 9000)
    assert (sales.debit, sales.credit, sales.net) == (0, 6000, -6000)
    assert (bank_balance.debit, bank_balance.credit, bank_balance.net) == (0, 3000, -3000)


async def test_database_isolation(session: AsyncSession) -> None:
    """Reuse codes and event IDs independently without mixing accounts, locks or reports."""
    ledger = Ledger(session)
    original = await ledger.post(**helpers.sale())
    before = await ledger.trial_balance(end=END)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    sqlite.configure(engine)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine) as second, second.begin():
            other = Ledger(second)
            foreign_amount = 5_000
            foreign_entry = await other.post(**helpers.sale(original.id, amount=foreign_amount))
            foreign_trial = await other.trial_balance()
            await other.close_period(original.date, original.date)
            assert await other.balance("Cash") == Decimal("50.00")
            assert await ledger.balance("Cash") == Decimal("10.01")
            assert await other.entry(original.id) == foreign_entry
            assert await ledger.entry(original.id) == original
            assert foreign_trial[0].net == foreign_amount
            assert await other.journal() == (foreign_entry,)
    finally:
        await engine.dispose()
    request = helpers.sale()
    assert await ledger.trial_balance(end=END) == before
    assert await ledger.journal(end=END) == (original,)
    assert {row.account for row in before} == {"Cash", "Sales"}
    recovered = await ledger.post(**request)
    assert {entry.id for entry in await ledger.journal(end=END)} == {original.id, recovered.id}


async def test_balances_across_batches(session: AsyncSession) -> None:
    """Count every movement even when a single account spans multiple batches."""
    ledger = Ledger(session)
    count = 1_250
    sale = helpers.sale(amount=1)
    sale["postings"] *= count
    await ledger.post(**sale)
    cash, sales = await ledger.trial_balance()
    assert cash.debit == sales.credit == count
    assert await ledger.balance(cash.account) == Decimal("12.50")


async def test_large_aggregate_reports_and_corrections_exceed_storage_range(session: AsyncSession) -> None:
    """Keep totals exact beyond posting bounds and signed 64-bit storage."""
    ledger = Ledger(session)
    limit = 9_000_000_000_000_000_000
    total = 2 * limit
    request = helpers.sale(amount=limit)
    first = await ledger.post(**request)
    second = await ledger.post(**helpers.sale(amount=limit))
    trial = await ledger.trial_balance(end=END)
    assert trial[0].debit == trial[1].credit == total
    assert await ledger.balance(trial[0].account) == Decimal("180000000000000000.00")
    assert trial[0].credit == trial[1].debit == 0
    assert {row.net for row in trial} == {total, -total}
    for entry in (first, second):
        await ledger.reverse(entry.id, id=uuid4(), date=entry.date, description="Correct sale")
    assert all(row.debit == row.credit == total and row.net == 0 for row in await ledger.trial_balance(end=END))
