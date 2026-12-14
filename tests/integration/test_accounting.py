import pytest
import asyncio
from uuid import uuid4
from tests import helpers
from datetime import date
from sqlmodel import SQLModel
from ezstorages import models
from sqlalchemy import Insert, func, event, select
from sqlalchemy.util import await_only
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

END = date(2026, 12, 31)


async def test_accounting_with_autoflush_disabled(engine: AsyncEngine) -> None:
    """Persist complete journals without relying on session autoflush."""
    async with AsyncSession(engine, autoflush=False) as session, session.begin():
        accounting = Accounting(session)
        request = helpers.sale()
        entry = await accounting.post(**request)
        assert await accounting.journal(end=END) == (entry,)
        assert await accounting.post(**request) == entry
        cash, sales = await accounting.trial_balance(end=END)
        assert cash.debit == sales.credit == request["postings"][0][1]
        assert cash.credit == sales.debit == 0
    async with AsyncSession(engine, autoflush=False) as session, session.begin():
        accounting = Accounting(session)
        assert await accounting.journal(end=END) == (entry,)
        assert await accounting.post(**request) == entry


async def test_reads_and_writes_require_a_host_transaction(engine: AsyncEngine) -> None:
    """Reject calls before autobegin and preserve the previously committed journal."""
    async with AsyncSession(engine) as session:
        async with session.begin():
            accounting = Accounting(session)
            original = await accounting.post(**helpers.sale())
        for report in (accounting.journal, accounting.trial_balance):
            with pytest.raises(ValueError, match="Begin a host transaction"):
                await report(end=END)
            assert not session.in_transaction()
        with pytest.raises(ValueError, match="Begin a host transaction"):
            await accounting.post(**helpers.sale())
        assert not session.in_transaction()
        async with session.begin():
            assert await accounting.journal(end=END) == (original,)


async def test_cancelled_post_rolls_back_its_inserted_header(session: AsyncSession) -> None:
    """Cancel between header and lines without losing earlier writes or the event ID."""
    accounting = Accounting(session)
    original = await accounting.post(**helpers.sale())
    inserted = asyncio.Event()
    blocked = asyncio.Event()
    connection = (await session.connection()).sync_connection

    def pause_after_header(_connection: object, statement: object, *_args: object) -> None:
        if isinstance(statement, Insert) and statement.table.name == models.Entry.__tablename__:
            inserted.set()
            await_only(blocked.wait())

    request = helpers.sale()
    event.listen(connection, "after_execute", pause_after_header)
    task = asyncio.create_task(accounting.post(**request))
    try:
        await asyncio.wait_for(inserted.wait(), timeout=5)
    finally:
        event.remove(connection, "after_execute", pause_after_header)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert session.in_transaction()
    assert await accounting.journal(end=END) == (original,)
    assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
    recovered = await accounting.post(**request)
    assert {entry.id for entry in await accounting.journal(end=END)} == {original.id, recovered.id}


async def test_journal_balances_dates_and_corrections(session: AsyncSession) -> None:
    """Read complete journals, filter inclusive dates, and post a correcting journal."""
    accounting = Accounting(session)
    request = helpers.sale(amount=10_000)
    original = await accounting.post(**request)
    assert original == (await accounting.journal(end=END))[0]
    later = await accounting.post(**(helpers.sale(amount=2_500) | {"date": date(2026, 2, 1)}))
    assert await accounting.journal(start=later.date, end=later.date) == (later,)
    assert await accounting.journal(end=date(2026, 1, 31)) == (original,)
    trial = await accounting.trial_balance(start=later.date, end=later.date)
    cash, sales = trial
    assert (cash.debit, cash.credit, cash.net) == (2500, 0, 2500)
    assert (sales.debit, sales.credit, sales.net) == (0, 2500, -2500)
    assert await accounting.balance(cash.account, start=later.date) == cash.net
    before = date(2025, 12, 31)
    assert await accounting.journal(end=before) == ()
    assert await accounting.trial_balance(end=before) == ()
    assert await accounting.balance("Bank") == 0
    correction = helpers.sale(amount=-10_000)
    correction.update(date=date(2026, 3, 1), description="Correct sale")
    corrected = await accounting.post(**correction)
    assert await accounting.post(**correction) == corrected
    cash_row = next(row for row in await accounting.trial_balance(end=END) if row.account == "Cash")
    assert (cash_row.debit, cash_row.credit, cash_row.net) == (12500, 10000, 2500)
    assert (await accounting.journal(end=END))[0] == original


async def test_rejections_and_retries_preserve_the_transaction(session: AsyncSession) -> None:
    """Retain exact retries and earlier writes after validation or idempotency failures."""
    accounting = Accounting(session)
    request = helpers.sale(amount=1_234)
    original = await accounting.post(**request)
    assert original.postings[0].amount == request["postings"][0][1]
    assert await accounting.post(**helpers.sale(request["id"], amount=1_234)) == original
    for changes in (
        {"description": "Changed"},
        {"date": date(2026, 2, 1)},
        {"postings": tuple(reversed(request["postings"]))},
        {"postings": helpers.sale(amount=2_468)["postings"]},
    ):
        with pytest.raises(ValueError, match="Entry ID"):
            await accounting.post(**(request | changes))
    postings = (("Cash", 1), ("Sales", -2))
    with pytest.raises(ValueError, match="sum exactly to zero"):
        await accounting.post(**(request | {"id": uuid4(), "postings": postings}))
    assert await accounting.post(**request) == original
    assert await accounting.journal(end=END) == (original,)
    await accounting.post(**(request | {"id": uuid4(), "date": date(1900, 1, 1)}))
    assert next(row.debit for row in await accounting.trial_balance(end=END) if row.account == "Cash") == 2 * request["postings"][0][1]


async def test_repeated_accounts_keep_journal_order_and_gross_movements(session: AsyncSession) -> None:
    """Keep individual posting order while aggregating both signs for the same account."""
    accounting = Accounting(session)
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
    entry = await accounting.post(**request)
    assert [(p.account, p.amount) for p in entry.postings] == list(request["postings"])
    assert await accounting.journal(end=END) == (entry,)
    balances = {row.account: row for row in await accounting.trial_balance(end=END)}
    cash = balances["Cash"]
    sales = balances["Sales"]
    bank_balance = balances[bank]
    assert (cash.debit, cash.credit, cash.net) == (10000, 1000, 9000)
    assert (sales.debit, sales.credit, sales.net) == (0, 6000, -6000)
    assert (bank_balance.debit, bank_balance.credit, bank_balance.net) == (0, 3000, -3000)


async def test_database_isolation(session: AsyncSession) -> None:
    """Reuse codes and event IDs independently without mixing accounts, locks or reports."""
    accounting = Accounting(session)
    original = await accounting.post(**helpers.sale())
    before = await accounting.trial_balance(end=END)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    helpers.configure_sqlite(engine.sync_engine)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine) as second, second.begin():
            other = Accounting(second)
            foreign_amount = 5_000
            foreign_entry = await other.post(**helpers.sale(original.id, amount=foreign_amount))
            foreign_trial = await other.trial_balance()
            await other.close_period(original.date, original.date)
            assert await other.balance("Cash") == foreign_amount
            assert await accounting.balance("Cash") == original.postings[0].amount
            assert await other.entry(original.id) == foreign_entry
            assert await accounting.entry(original.id) == original
            assert foreign_trial[0].net == foreign_amount
            assert await other.journal() == (foreign_entry,)
    finally:
        await engine.dispose()
    request = helpers.sale()
    assert await accounting.trial_balance(end=END) == before
    assert await accounting.journal(end=END) == (original,)
    assert {row.account for row in before} == {"Cash", "Sales"}
    recovered = await accounting.post(**request)
    assert {entry.id for entry in await accounting.journal(end=END)} == {original.id, recovered.id}


async def test_balances_across_batches(session: AsyncSession) -> None:
    """Count every movement even when a single account spans multiple batches."""
    accounting = Accounting(session)
    count = 1_250
    sale = helpers.sale(amount=1)
    sale["postings"] *= count
    await accounting.post(**sale)
    cash, sales = await accounting.trial_balance()
    assert cash.debit == sales.credit == count
    assert await accounting.balance(cash.account) == count


async def test_large_aggregate_reports_and_corrections_exceed_storage_range(session: AsyncSession) -> None:
    """Keep totals exact beyond posting bounds and signed 64-bit storage."""
    accounting = Accounting(session)
    limit = 9_000_000_000_000_000_000
    total = 2 * limit
    request = helpers.sale(amount=limit)
    first = await accounting.post(**request)
    second = await accounting.post(**helpers.sale(amount=limit))
    trial = await accounting.trial_balance(end=END)
    assert trial[0].debit == trial[1].credit == total
    assert await accounting.balance(trial[0].account) == total
    assert trial[0].credit == trial[1].debit == 0
    assert {row.net for row in trial} == {total, -total}
    for entry in (first, second):
        await accounting.reverse(entry.id, id=uuid4(), date=entry.date, description="Correct sale")
    assert all(row.debit == row.credit == total and row.net == 0 for row in await accounting.trial_balance(end=END))
