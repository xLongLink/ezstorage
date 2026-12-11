import pytest
import asyncio
from tests import helpers
from decimal import Decimal, localcontext
from datetime import date
from blackhole import Accounting, models, schemas, exceptions
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

END = schemas.ReportFilter(end=date(2026, 12, 31))


async def test_reads_and_writes_require_a_host_transaction(engine: AsyncEngine) -> None:
    """Reject calls before autobegin and preserve the previously committed journal."""
    async with AsyncSession(engine) as session:
        async with session.begin():
            accounting, accounts = await helpers.setup(session)
            original = await accounting.post(helpers.sale(accounts))
        with pytest.raises(exceptions.AccountingError, match="Begin a host transaction"):
            await accounting.journal(END)
        assert not session.in_transaction()
        with pytest.raises(exceptions.AccountingError, match="Begin a host transaction"):
            await accounting.post(helpers.sale(accounts, key="outside"))
        assert not session.in_transaction()
        async with session.begin():
            assert await accounting.journal(END) == (original,)


async def test_cancelled_post_rolls_back_its_flushed_header(session: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> None:
    """Cancel between header and lines without losing earlier writes or the retry key."""
    accounting, accounts = await helpers.setup(session)
    original = await accounting.post(helpers.sale(accounts))
    flushed = asyncio.Event()
    blocked = asyncio.Event()
    flush = session.flush

    async def flush_then_wait() -> None:
        await flush()
        flushed.set()
        await blocked.wait()

    request = helpers.sale(accounts, key="cancelled")
    with monkeypatch.context() as patch:
        patch.setattr(session, "flush", flush_then_wait)
        task = asyncio.create_task(accounting.post(request))
        try:
            await asyncio.wait_for(flushed.wait(), timeout=5)
        finally:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
    assert session.in_transaction()
    assert await accounting.journal(END) == (original,)
    assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
    recovered = await accounting.post(request)
    assert {entry.id for entry in await accounting.journal(END)} == {original.id, recovered.id}


async def test_journal_balances_dates_and_linked_reversal(session: AsyncSession) -> None:
    """Read complete journals, filter inclusive dates, and reverse an entry exactly once."""
    accounting, accounts = await helpers.setup(session)
    request = helpers.sale(accounts, amount="100.000")
    original = await accounting.post(request)
    assert original == (await accounting.journal(END))[0]
    assert original.actor == "test:accountant"
    later = await accounting.post(helpers.sale(accounts, key="later", amount="25").model_copy(update={"date": date(2026, 2, 1)}))
    filters = schemas.ReportFilter(start=date(2026, 2, 1), end=date(2026, 2, 1))
    assert await accounting.journal(filters.model_copy(update={"account_id": accounts["Cash"]})) == (later,)
    assert await accounting.journal(schemas.ReportFilter(end=date(2026, 1, 31))) == (original,)
    trial = await accounting.trial_balance(filters)
    assert trial.debit == trial.credit == 25
    cash_report = await accounting.trial_balance(filters.model_copy(update={"account_id": accounts["Cash"]}))
    sales_report = await accounting.trial_balance(filters.model_copy(update={"account_id": accounts["Sales"]}))
    assert len(cash_report.rows) == len(sales_report.rows) == 1
    cash, sales = cash_report.rows[0], sales_report.rows[0]
    assert (cash.debit, cash.credit, cash.net) == (25, 0, 25)
    assert (sales.debit, sales.credit, sales.net) == (0, 25, -25)
    empty = schemas.ReportFilter(end=date(2025, 12, 31), account_id=accounts["Cash"])
    assert await accounting.journal(empty) == ()
    empty_trial = await accounting.trial_balance(empty)
    assert len(empty_trial.rows) == 1
    assert empty_trial.debit == empty_trial.credit == empty_trial.rows[0].net == 0
    unused = await accounting.create_account(schemas.AccountConfig(code="Bank", name="Bank"))
    unused_filter = END.model_copy(update={"account_id": unused.id})
    assert await accounting.journal(unused_filter) == ()
    unused_trial = await accounting.trial_balance(unused_filter)
    assert len(unused_trial.rows) == 1
    assert unused_trial.debit == unused_trial.credit == unused_trial.rows[0].net == 0
    reversal = await accounting.reverse(original.id, date=date(2026, 3, 1), key="reverse", description="Reverse sale")
    assert reversal.reverses_id == original.id
    assert tuple(posting.amount for posting in reversal.postings) == (Decimal("-100.00"), Decimal("100.00"))
    assert await accounting.reverse(original.id, date=date(2026, 3, 1), key="reverse", description="Reverse sale") == reversal
    with pytest.raises(exceptions.IdempotencyError):
        await accounting.post(
            schemas.Journal(date=reversal.date, key=reversal.key, description=reversal.description, postings=reversal.postings)
        )
    with pytest.raises(exceptions.AccountingError, match="already has a direct reversal"):
        await accounting.reverse(original.id, date=date(2026, 3, 1), key="second", description="Duplicate")
    assert (await accounting.trial_balance(END.model_copy(update={"account_id": accounts["Cash"]}))).rows[0].net == 25
    assert (await accounting.journal(END))[0] == original


async def test_rejections_and_retries_preserve_the_transaction(session: AsyncSession) -> None:
    """Retain exact retries and earlier writes after validation or idempotency failures."""
    accounting, accounts = await helpers.setup(session)
    request = helpers.sale(accounts, amount="12.3400")
    original = await accounting.post(request)
    assert await accounting.post(helpers.sale(accounts, amount="12.34")) == original
    for changes in (
        {"description": "Changed"},
        {"date": date(2026, 2, 1)},
        {"postings": tuple(reversed(request.postings))},
        {"postings": helpers.sale(accounts, amount="24.68").postings},
    ):
        with pytest.raises(exceptions.IdempotencyError):
            await accounting.post(request.model_copy(update=changes))
    other_actor = Accounting(session, accounting.ledger_id, actor="other", grants=frozenset({accounting.ledger_id}))
    with pytest.raises(exceptions.IdempotencyError):
        await other_actor.post(request)
    padded_actor = Accounting(session, accounting.ledger_id, actor=" other ", grants=frozenset({accounting.ledger_id}))
    padded_request = request.model_copy(update={"key": "padded-actor"})
    padded_entry = await padded_actor.post(padded_request)
    assert await padded_actor.post(padded_request) == padded_entry
    with pytest.raises(exceptions.IdempotencyError):
        await other_actor.post(padded_request)
    for amounts in (("1", "-2"), ("0", "0"), ("1.001", "-1.001")):
        postings = tuple(
            schemas.Posting(account_id=account_id, amount=amount) for account_id, amount in zip(accounts.values(), amounts, strict=True)
        )
        with pytest.raises(exceptions.AccountingError):
            await accounting.post(request.model_copy(update={"key": "invalid", "postings": postings}))
    assert await accounting.post(request) == original
    assert {entry.id for entry in await accounting.journal(END)} == {original.id, padded_entry.id}
    await accounting.post(request.model_copy(update={"key": "old-date", "date": date(1900, 1, 1)}))
    assert (await accounting.trial_balance(END)).debit == Decimal("37.02")


async def test_ledger_isolation_and_grants(session: AsyncSession) -> None:
    """Reject foreign identifiers and unauthorized reads and writes without changing state."""
    accounting, accounts = await helpers.setup(session)
    other, foreign = await helpers.setup(session)
    original = await accounting.post(helpers.sale(accounts))
    foreign_entry = await other.post(helpers.sale(foreign))
    before = await accounting.trial_balance(END)
    for duplicate in (
        schemas.AccountConfig(code="Cash", name="Duplicate code"),
        schemas.AccountConfig(id=accounts["Cash"], code="Duplicate", name="Duplicate ID"),
    ):
        with pytest.raises(IntegrityError):
            await accounting.create_account(duplicate)
    request = helpers.sale(accounts, key="invalid")
    with pytest.raises(exceptions.AccountingError, match="belong to this ledger"):
        await accounting.post(
            request.model_copy(update={"postings": (request.postings[0], schemas.Posting(account_id=foreign["Sales"], amount="-10.01"))})
        )
    with pytest.raises(exceptions.AccountingError, match="not found"):
        await accounting.reverse(foreign_entry.id, date=date(2026, 1, 1), key="foreign", description="Foreign")
    with pytest.raises(exceptions.AccountingError, match="not found"):
        await accounting.trial_balance(END.model_copy(update={"account_id": foreign["Cash"]}))
    with pytest.raises(exceptions.AccountingError, match="not found"):
        await accounting.journal(END.model_copy(update={"account_id": foreign["Cash"]}))
    denied = Accounting(session, accounting.ledger_id, actor="outsider", grants=frozenset({other.ledger_id}))
    with pytest.raises(exceptions.AccessError):
        await denied.create_ledger(schemas.LedgerConfig(name="Denied", currency="USD"))
    with pytest.raises(exceptions.AccessError):
        await denied.journal(END)
    with pytest.raises(exceptions.AccessError):
        await denied.trial_balance(END)
    with pytest.raises(exceptions.AccessError):
        await denied.post(helpers.sale(accounts, key="denied"))
    with pytest.raises(exceptions.AccessError):
        await denied.create_account(schemas.AccountConfig(code="Denied", name="Denied"))
    with pytest.raises(exceptions.AccessError):
        await denied.reverse(original.id, date=date(2026, 1, 1), key="denied", description="Denied")
    assert await accounting.trial_balance(END) == before
    assert await accounting.journal(END) == (original,)
    assert await other.journal(END) == (foreign_entry,)


async def test_large_aggregate_reports_and_reversals_ignore_decimal_context(session: AsyncSession) -> None:
    """Keep totals exact beyond posting bounds under low ambient Decimal precision."""
    accounting, accounts = await helpers.setup(session)
    request = helpers.sale(accounts, amount="90000000000000000.00")
    with localcontext() as context:
        context.prec = 2
        first = await accounting.post(request)
        second = await accounting.post(request.model_copy(update={"key": "large:second"}))
        trial = await accounting.trial_balance(END)
        assert trial.debit == trial.credit == Decimal("180000000000000000.00")
        assert {row.net for row in trial.rows} == {Decimal("180000000000000000.00"), Decimal("-180000000000000000.00")}
        for entry in (first, second):
            await accounting.reverse(entry.id, date=entry.date, key=f"reverse:{entry.key}", description="Reverse")
        assert all(row.net == 0 for row in (await accounting.trial_balance(END)).rows)


async def test_sqlite_legacy_driver_does_not_commit_released_savepoints() -> None:
    """Roll back library writes when legacy SQLite has not started a physical transaction."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async def fail_host_transaction() -> None:
        async with AsyncSession(engine) as session, session.begin():
            await helpers.setup(session)
            raise RuntimeError("host failure")

    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)
        with pytest.raises(RuntimeError, match="host failure"):
            await fail_host_transaction()
        async with AsyncSession(engine) as session:
            assert await session.scalar(select(func.count()).select_from(models.Ledger)) == 0
    finally:
        await engine.dispose()
