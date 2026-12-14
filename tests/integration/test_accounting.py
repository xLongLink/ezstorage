import pytest
import asyncio
from uuid import uuid4
from tests import helpers
from decimal import Decimal, localcontext
from datetime import date
from sqlmodel import SQLModel
from ezstorages import models, schemas, database
from sqlalchemy import Insert, func, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.util import await_only
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

END = date(2026, 12, 31)


async def test_uninitialized_database_preserves_the_host_transaction(session: AsyncSession) -> None:
    """Reject reads and writes until initialization succeeds."""
    accounts = {"Cash": uuid4(), "Sales": uuid4()}
    missing = Accounting(session, actor="test:accountant")
    for report in (missing.journal, missing.trial_balance):
        with pytest.raises(ValueError, match="not initialized"):
            await report(end=END)
        assert session.in_transaction()
    with pytest.raises(ValueError, match="not initialized"):
        await missing.create_account(code="Cash")
    assert session.in_transaction()
    with pytest.raises(ValueError, match="not initialized"):
        await missing.post(helpers.sale(accounts))
    assert session.in_transaction()
    await missing.initialize()
    account = await missing.create_account(code="Cash")
    assert await missing.chart() == (account,)
    assert await missing.journal(end=END) == ()


async def test_maximum_length_actor_survives_posting_and_retry(session: AsyncSession) -> None:
    """Preserve the full accepted actor identity through persistence and idempotency."""
    accounting, accounts = await helpers.setup(session)
    actor = "a" * 255
    accounting = Accounting(session, actor=actor)
    request = helpers.sale(accounts)
    entry = await accounting.post(request)
    assert entry.actor == actor
    assert await accounting.journal(end=END) == (entry,)
    assert await accounting.post(request) == entry


async def test_singleton_settings_preserve_existing_work(session: AsyncSession) -> None:
    """Reject reinitialization and attempts to bypass the singleton key."""
    accounting, accounts = await helpers.setup(session)
    original = await accounting.post(helpers.sale(accounts))
    with pytest.raises(IntegrityError):
        await Accounting(session, actor="another").initialize(currency="EUR")
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            session.add(models.Settings(singleton=2, currency="EUR"))
    assert session.in_transaction()
    assert await accounting.journal(end=END) == (original,)
    recovered = await accounting.post(helpers.sale(accounts, key="recovered"))
    assert {entry.id for entry in await accounting.journal(end=END)} == {original.id, recovered.id}
    cash = next(row for row in await accounting.trial_balance(end=END) if row.account.id == accounts["Cash"])
    assert cash.net == Decimal("20.02")


async def test_accounting_with_autoflush_disabled(engine: AsyncEngine) -> None:
    """Persist accounts and complete journals without relying on session autoflush."""
    async with AsyncSession(engine, autoflush=False) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        request = helpers.sale(accounts)
        entry = await accounting.post(request)
        assert await accounting.journal(end=END) == (entry,)
        assert await accounting.post(request) == entry
        cash, sales = await accounting.trial_balance(end=END)
        assert cash.debit == sales.credit == Decimal("10.01")
        assert cash.credit == sales.debit == 0
    async with AsyncSession(engine, autoflush=False) as session, session.begin():
        accounting = Accounting(session, actor="test:accountant")
        assert await accounting.journal(end=END) == (entry,)
        assert await accounting.post(request) == entry


async def test_reads_and_writes_require_a_host_transaction(engine: AsyncEngine) -> None:
    """Reject calls before autobegin and preserve the previously committed journal."""
    async with AsyncSession(engine) as session:
        async with session.begin():
            accounting, accounts = await helpers.setup(session)
            original = await accounting.post(helpers.sale(accounts))
        for report in (accounting.journal, accounting.trial_balance):
            with pytest.raises(ValueError, match="Begin a host transaction"):
                await report(end=END)
            assert not session.in_transaction()
        with pytest.raises(ValueError, match="Begin a host transaction"):
            await accounting.post(helpers.sale(accounts, key="outside"))
        assert not session.in_transaction()
        async with session.begin():
            assert await accounting.journal(end=END) == (original,)


async def test_cancelled_post_rolls_back_its_inserted_header(session: AsyncSession) -> None:
    """Cancel between header and lines without losing earlier writes or the retry key."""
    accounting, accounts = await helpers.setup(session)
    original = await accounting.post(helpers.sale(accounts))
    inserted = asyncio.Event()
    blocked = asyncio.Event()
    connection = (await session.connection()).sync_connection

    def pause_after_header(_connection: object, statement: object, *_args: object) -> None:
        if isinstance(statement, Insert) and statement.table.name == models.Entry.__tablename__:
            inserted.set()
            await_only(blocked.wait())

    request = helpers.sale(accounts, key="cancelled")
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
    accounting, accounts = await helpers.setup(session)
    request = helpers.sale(accounts, amount="100.000")
    original = await accounting.post(request)
    assert original == (await accounting.journal(end=END))[0]
    assert original.actor == "test:accountant"
    later = await accounting.post(helpers.sale(accounts, key="later", amount="25").model_copy(update={"date": date(2026, 2, 1)}))
    assert await accounting.journal(start=later.date, end=later.date) == (later,)
    assert await accounting.journal(end=date(2026, 1, 31)) == (original,)
    trial = await accounting.trial_balance(start=later.date, end=later.date)
    cash, sales = trial
    assert (cash.debit, cash.credit, cash.net) == (25, 0, 25)
    assert (sales.debit, sales.credit, sales.net) == (0, 25, -25)
    assert await accounting.balance(cash.account, start=later.date) == cash.net
    before = date(2025, 12, 31)
    assert await accounting.journal(end=before) == ()
    empty_trial = await accounting.trial_balance(end=before)
    assert [row.account for row in empty_trial] == [cash.account, sales.account]
    assert all(row.debit == row.credit == row.net == 0 for row in empty_trial)
    unused = await accounting.create_account(code="Bank")
    unused_row = next(row for row in await accounting.trial_balance(end=END) if row.account.id == unused.id)
    assert unused_row.debit == unused_row.credit == unused_row.net == 0
    correction = helpers.sale(accounts, key="correction", amount="-100").model_copy(
        update={"date": date(2026, 3, 1), "description": "Correct sale"},
    )
    corrected = await accounting.post(correction)
    assert await accounting.post(correction) == corrected
    cash_row = next(row for row in await accounting.trial_balance(end=END) if row.account.id == accounts["Cash"])
    assert (cash_row.debit, cash_row.credit, cash_row.net) == (125, 100, 25)
    assert (await accounting.journal(end=END))[0] == original


async def test_rejections_and_retries_preserve_the_transaction(session: AsyncSession) -> None:
    """Retain exact retries and earlier writes after validation or idempotency failures."""
    accounting, accounts = await helpers.setup(session)
    request = helpers.sale(accounts, amount="12.3400")
    original = await accounting.post(request)
    assert str(original.postings[0].amount) == "12.34"
    assert await accounting.post(helpers.sale(accounts, amount="12.34")) == original
    for changes in (
        {"description": "Changed"},
        {"date": date(2026, 2, 1)},
        {"postings": tuple(reversed(request.postings))},
        {"postings": helpers.sale(accounts, amount="24.68").postings},
    ):
        with pytest.raises(ValueError, match="Idempotency key"):
            await accounting.post(request.model_copy(update=changes))
    other_actor = Accounting(session, actor="other")
    with pytest.raises(ValueError, match="Idempotency key"):
        await other_actor.post(request)
    padded_actor = Accounting(session, actor=" other ")
    padded_request = request.model_copy(update={"key": "padded-actor"})
    padded_entry = await padded_actor.post(padded_request)
    assert padded_entry.actor == " other "
    assert await padded_actor.post(padded_request) == padded_entry
    with pytest.raises(ValueError, match="Idempotency key"):
        await other_actor.post(padded_request)
    for amounts in (("1", "-2"), ("0", "0"), ("1.001", "-1.001")):
        postings = tuple(
            schemas.Posting(account_id=account_id, amount=amount) for account_id, amount in zip(accounts.values(), amounts, strict=True)
        )
        with pytest.raises(ValueError, match=r"nonzero postings must sum exactly to zero|fractional minor units"):
            await accounting.post(request.model_copy(update={"key": "invalid", "postings": postings}))
    assert await accounting.post(request) == original
    assert {entry.id for entry in await accounting.journal(end=END)} == {original.id, padded_entry.id}
    await accounting.post(request.model_copy(update={"key": "old-date", "date": date(1900, 1, 1)}))
    assert next(row.debit for row in await accounting.trial_balance(end=END) if row.account.id == accounts["Cash"]) == Decimal("37.02")


async def test_repeated_accounts_keep_journal_order_and_gross_movements(session: AsyncSession) -> None:
    """Keep individual posting order while aggregating both signs for the same account."""
    accounting, accounts = await helpers.setup(session)
    bank = await accounting.create_account(code="Bank")
    request = schemas.Journal(
        key="split",
        date=date(2026, 1, 1),
        description="Split settlement",
        postings=(
            schemas.Posting(account_id=accounts["Cash"], amount="100"),
            schemas.Posting(account_id=accounts["Sales"], amount="-60"),
            schemas.Posting(account_id=accounts["Cash"], amount="-10"),
            schemas.Posting(account_id=bank.id, amount="-30"),
        ),
    )
    entry = await accounting.post(request)
    assert entry.postings == request.postings
    assert await accounting.journal(end=END) == (entry,)
    balances = {row.account.id: row for row in await accounting.trial_balance(end=END)}
    cash = balances[accounts["Cash"]]
    sales = balances[accounts["Sales"]]
    bank_balance = balances[bank.id]
    assert (cash.debit, cash.credit, cash.net) == (100, 10, 90)
    assert (sales.debit, sales.credit, sales.net) == (0, 60, -60)
    assert (bank_balance.debit, bank_balance.credit, bank_balance.net) == (0, 30, -30)


async def test_database_isolation(session: AsyncSession) -> None:
    """Reuse codes and keys independently without mixing accounts, locks or reports."""
    accounting, accounts = await helpers.setup(session)
    original = await accounting.post(helpers.sale(accounts))
    before = await accounting.trial_balance(end=END)
    engine = database.create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine) as second, second.begin():
            other, foreign = await helpers.setup(second)
            foreign_entry = await other.post(helpers.sale(foreign, amount="50"))
            foreign_trial = await other.trial_balance()
            shared_id = await other.create_account(account_id=accounts["Cash"], code="Bank")
            with pytest.raises(ValueError, match="belong to this ledger"):
                await accounting.transfer(
                    debit=shared_id,
                    credit=before[1].account,
                    amount="10.01",
                    date=original.date,
                    key=original.key,
                    description=original.description,
                )
            await other.close_period(original.date, original.date)
            with pytest.raises(ValueError, match="belong to this ledger"):
                await other.balance(before[0].account)
            with pytest.raises(ValueError, match="not found"):
                await other.reverse(original.id, date=original.date, key="undo", description="Wrong database")
            assert foreign_trial[0].net == Decimal("50.00")
            assert await other.journal() == (foreign_entry,)
            assert foreign_trial[0].account.source_id != before[0].account.source_id
    finally:
        await engine.dispose()
    with pytest.raises(IntegrityError):
        await accounting.create_account(code="Cash")
    with pytest.raises(IntegrityError):
        await accounting.create_account(code="Duplicate", account_id=accounts["Cash"])
    request = helpers.sale(accounts, key="invalid")
    for account_id in (foreign["Sales"], uuid4()):
        with pytest.raises(ValueError, match="belong to this ledger"):
            await accounting.post(
                request.model_copy(update={"postings": (request.postings[0], schemas.Posting(account_id=account_id, amount="-10.01"))}),
            )
        assert session.in_transaction()
    assert await accounting.trial_balance(end=END) == before
    assert await accounting.journal(end=END) == (original,)
    assert {row.account.id for row in before} == set(accounts.values())
    recovered = await accounting.post(request)
    assert {entry.id for entry in await accounting.journal(end=END)} == {original.id, recovered.id}


async def test_balances_across_batches(session: AsyncSession) -> None:
    """Count every movement even when a single account spans multiple batches."""
    accounting, accounts = await helpers.setup(session)
    sale = helpers.sale(accounts, amount="0.01")
    await accounting.post(sale.model_copy(update={"postings": sale.postings * 1250}))
    cash, sales = await accounting.trial_balance()
    assert cash.debit == sales.credit == Decimal("12.50")
    assert await accounting.balance(cash.account) == Decimal("12.50")


async def test_large_aggregate_reports_and_corrections_ignore_decimal_context(session: AsyncSession) -> None:
    """Keep totals exact beyond posting bounds under low ambient Decimal precision."""
    accounting, accounts = await helpers.setup(session)
    request = helpers.sale(accounts, amount="90000000000000000.00")
    with localcontext() as context:
        context.prec = 2
        first = await accounting.post(request)
        second = await accounting.post(request.model_copy(update={"key": "large:second"}))
        trial = await accounting.trial_balance(end=END)
        assert trial[0].debit == trial[1].credit == Decimal("180000000000000000.00")
        assert await accounting.balance(trial[0].account) == Decimal("180000000000000000.00")
        assert trial[0].credit == trial[1].debit == 0
        assert {row.net for row in trial} == {Decimal("180000000000000000.00"), Decimal("-180000000000000000.00")}
        for entry in (first, second):
            await accounting.post(helpers.sale(accounts, key=f"correct:{entry.key}", amount="-90000000000000000.00"))
        assert all(
            row.debit == row.credit == Decimal("180000000000000000.00") and row.net == 0 for row in await accounting.trial_balance(end=END)
        )
