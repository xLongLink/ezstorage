import pytest
import asyncio
from tests import helpers
from datetime import date
from sqlmodel import SQLModel
from ezstorages import models, schemas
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
        entry = await accounting.post(request)
        assert await accounting.journal(end=END) == (entry,)
        assert await accounting.post(request) == entry
        cash, sales = await accounting.trial_balance(end=END)
        assert cash.debit == sales.credit == request.postings[0].amount
        assert cash.credit == sales.debit == 0
    async with AsyncSession(engine, autoflush=False) as session, session.begin():
        accounting = Accounting(session)
        assert await accounting.journal(end=END) == (entry,)
        assert await accounting.post(request) == entry


async def test_reads_and_writes_require_a_host_transaction(engine: AsyncEngine) -> None:
    """Reject calls before autobegin and preserve the previously committed journal."""
    async with AsyncSession(engine) as session:
        async with session.begin():
            accounting = Accounting(session)
            original = await accounting.post(helpers.sale())
        for report in (accounting.journal, accounting.trial_balance):
            with pytest.raises(ValueError, match="Begin a host transaction"):
                await report(end=END)
            assert not session.in_transaction()
        with pytest.raises(ValueError, match="Begin a host transaction"):
            await accounting.post(helpers.sale(key="outside"))
        assert not session.in_transaction()
        async with session.begin():
            assert await accounting.journal(end=END) == (original,)


async def test_cancelled_post_rolls_back_its_inserted_header(session: AsyncSession) -> None:
    """Cancel between header and lines without losing earlier writes or the retry key."""
    accounting = Accounting(session)
    original = await accounting.post(helpers.sale())
    inserted = asyncio.Event()
    blocked = asyncio.Event()
    connection = (await session.connection()).sync_connection

    def pause_after_header(_connection: object, statement: object, *_args: object) -> None:
        if isinstance(statement, Insert) and statement.table.name == models.Entry.__tablename__:
            inserted.set()
            await_only(blocked.wait())

    request = helpers.sale(key="cancelled")
    event.listen(connection, "after_execute", pause_after_header)
    task = asyncio.create_task(accounting.post(request))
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
    recovered = await accounting.post(request)
    assert {entry.id for entry in await accounting.journal(end=END)} == {original.id, recovered.id}


async def test_journal_balances_dates_and_corrections(session: AsyncSession) -> None:
    """Read complete journals, filter inclusive dates, and post a correcting journal."""
    accounting = Accounting(session)
    request = helpers.sale(amount=10_000)
    original = await accounting.post(request)
    assert original == (await accounting.journal(end=END))[0]
    later = await accounting.post(helpers.sale(key="later", amount=2_500).model_copy(update={"date": date(2026, 2, 1)}))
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
    correction = helpers.sale(key="correction", amount=-10_000).model_copy(
        update={"date": date(2026, 3, 1), "description": "Correct sale"},
    )
    corrected = await accounting.post(correction)
    assert await accounting.post(correction) == corrected
    cash_row = next(row for row in await accounting.trial_balance(end=END) if row.account == "Cash")
    assert (cash_row.debit, cash_row.credit, cash_row.net) == (12500, 10000, 2500)
    assert (await accounting.journal(end=END))[0] == original


async def test_rejections_and_retries_preserve_the_transaction(session: AsyncSession) -> None:
    """Retain exact retries and earlier writes after validation or idempotency failures."""
    accounting = Accounting(session)
    request = helpers.sale(amount=1_234)
    original = await accounting.post(request)
    assert original.postings[0].amount == request.postings[0].amount
    assert await accounting.post(helpers.sale(amount=1_234)) == original
    for changes in (
        {"description": "Changed"},
        {"date": date(2026, 2, 1)},
        {"postings": tuple(reversed(request.postings))},
        {"postings": helpers.sale(amount=2_468).postings},
    ):
        with pytest.raises(ValueError, match="Idempotency key"):
            await accounting.post(request.model_copy(update=changes))
    for amounts in ((1, -2), (0, 0)):
        postings = tuple(
            schemas.Posting(account=account, amount=amount) for account, amount in zip(("Cash", "Sales"), amounts, strict=True)
        )
        with pytest.raises(ValueError, match="nonzero postings must sum exactly to zero"):
            await accounting.post(request.model_copy(update={"key": "invalid", "postings": postings}))
    assert await accounting.post(request) == original
    assert await accounting.journal(end=END) == (original,)
    await accounting.post(request.model_copy(update={"key": "old-date", "date": date(1900, 1, 1)}))
    assert next(row.debit for row in await accounting.trial_balance(end=END) if row.account == "Cash") == 2 * request.postings[0].amount


async def test_repeated_accounts_keep_journal_order_and_gross_movements(session: AsyncSession) -> None:
    """Keep individual posting order while aggregating both signs for the same account."""
    accounting = Accounting(session)
    bank = "Bank"
    request = schemas.Journal(
        key="split",
        date=date(2026, 1, 1),
        description="Split settlement",
        postings=(
            schemas.Posting(account="Cash", amount=10_000),
            schemas.Posting(account="Sales", amount=-6_000),
            schemas.Posting(account="Cash", amount=-1_000),
            schemas.Posting(account=bank, amount=-3_000),
        ),
    )
    entry = await accounting.post(request)
    assert [(p.account, p.amount) for p in entry.postings] == [(p.account, p.amount) for p in request.postings]
    assert await accounting.journal(end=END) == (entry,)
    balances = {row.account: row for row in await accounting.trial_balance(end=END)}
    cash = balances["Cash"]
    sales = balances["Sales"]
    bank_balance = balances[bank]
    assert (cash.debit, cash.credit, cash.net) == (10000, 1000, 9000)
    assert (sales.debit, sales.credit, sales.net) == (0, 6000, -6000)
    assert (bank_balance.debit, bank_balance.credit, bank_balance.net) == (0, 3000, -3000)


async def test_database_isolation(session: AsyncSession) -> None:
    """Reuse codes and keys independently without mixing accounts, locks or reports."""
    accounting = Accounting(session)
    original = await accounting.post(helpers.sale())
    before = await accounting.trial_balance(end=END)
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    helpers.configure_sqlite(engine.sync_engine)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine) as second, second.begin():
            other = Accounting(second)
            foreign_amount = 5_000
            foreign_entry = await other.post(helpers.sale(amount=foreign_amount))
            foreign_trial = await other.trial_balance()
            await other.close_period(original.date, original.date)
            assert await other.balance("Cash") == foreign_amount
            assert await accounting.balance("Cash") == original.postings[0].amount
            with pytest.raises(ValueError, match="not found"):
                await other.reverse(original.id, date=original.date, key="undo", description="Wrong database")
            assert foreign_trial[0].net == foreign_amount
            assert await other.journal() == (foreign_entry,)
    finally:
        await engine.dispose()
    request = helpers.sale(key="next")
    assert await accounting.trial_balance(end=END) == before
    assert await accounting.journal(end=END) == (original,)
    assert {row.account for row in before} == {"Cash", "Sales"}
    recovered = await accounting.post(request)
    assert {entry.id for entry in await accounting.journal(end=END)} == {original.id, recovered.id}


async def test_balances_across_batches(session: AsyncSession) -> None:
    """Count every movement even when a single account spans multiple batches."""
    accounting = Accounting(session)
    count = 1_250
    sale = helpers.sale(amount=1)
    await accounting.post(sale.model_copy(update={"postings": sale.postings * count}))
    cash, sales = await accounting.trial_balance()
    assert cash.debit == sales.credit == count
    assert await accounting.balance(cash.account) == count


async def test_large_aggregate_reports_and_corrections_exceed_storage_range(session: AsyncSession) -> None:
    """Keep totals exact beyond posting bounds and signed 64-bit storage."""
    accounting = Accounting(session)
    limit = 9_000_000_000_000_000_000
    total = 2 * limit
    request = helpers.sale(amount=limit)
    first = await accounting.post(request)
    second = await accounting.post(request.model_copy(update={"key": "large:second"}))
    trial = await accounting.trial_balance(end=END)
    assert trial[0].debit == trial[1].credit == total
    assert await accounting.balance(trial[0].account) == total
    assert trial[0].credit == trial[1].debit == 0
    assert {row.net for row in trial} == {total, -total}
    for entry in (first, second):
        await accounting.post(helpers.sale(key=f"correct:{entry.key}", amount=-limit))
    assert all(row.debit == row.credit == total and row.net == 0 for row in await accounting.trial_balance(end=END))
