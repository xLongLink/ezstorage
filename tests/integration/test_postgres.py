import pytest
import asyncio
from uuid import UUID, uuid4
from tests import helpers, conftest
from decimal import Decimal
from datetime import date
from ezstorage import Accounting, models, schemas, exceptions
from sqlalchemy import Uuid, Table, Column, Engine, Integer, MetaData, Connection, func, text, event, select
from sqlalchemy.exc import IntegrityError, PendingRollbackError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine


async def seeded(engine: AsyncEngine) -> tuple[UUID, dict[str, UUID]]:
    """Commit a ledger so concurrent sessions can operate on the same scope."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        return accounting.ledger_id, accounts


async def test_concurrent_posting_and_idempotency(engine: AsyncEngine) -> None:
    """Serialize concurrent retries without duplicating entries or losing independent writes."""
    ledger_id, accounts = await seeded(engine)

    async def post(key: str) -> UUID:
        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, ledger_id, actor="postgres:accountant")
            return (await accounting.post(helpers.sale(accounts, key))).id

    repeated = await asyncio.wait_for(asyncio.gather(*(post("same") for _ in range(8))), timeout=20)
    assert len(set(repeated)) == 1
    unique = await asyncio.wait_for(asyncio.gather(*(post(f"unique:{index}") for index in range(8))), timeout=20)
    assert len(set(unique)) == 8
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        filters = schemas.ReportFilter(end=date(2026, 12, 31))
        trial = await accounting.trial_balance(filters)
        assert trial[0].debit == trial[1].credit == Decimal("90.09")
        assert trial[0].credit == trial[1].debit == 0
        assert len(await accounting.journal(filters)) == 9
        with pytest.raises(exceptions.IdempotencyError):
            await accounting.post(helpers.sale(accounts, "same").model_copy(update={"description": "Changed"}))


async def test_business_and_accounting_rollback_together(engine: AsyncEngine) -> None:
    """Commit or roll back host business records and accounting entries together."""
    ledger_id, accounts = await seeded(engine)
    metadata = MetaData()
    business = Table("host_operations", metadata, Column("id", Uuid, primary_key=True), Column("amount", Integer))
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    operation_id = uuid4()
    request = helpers.sale(accounts, "rollback")

    async def fail_host_transaction() -> None:
        async with AsyncSession(engine) as session, session.begin():
            await session.execute(business.insert().values(id=operation_id, amount=1001))
            accounting = Accounting(session, ledger_id, actor="postgres:accountant")
            await accounting.post(request)
            raise RuntimeError("business failure")

    with pytest.raises(RuntimeError, match="business failure"):
        await fail_host_transaction()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 0
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert not await accounting.journal(schemas.ReportFilter(end=date(2026, 12, 31)))
        await session.execute(business.insert().values(id=operation_id, amount=1001))
        recovered = await accounting.post(request)
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 1
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert await accounting.journal(schemas.ReportFilter(end=date(2026, 12, 31))) == (recovered,)
        assert await accounting.post(request) == recovered
        assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
        assert await session.scalar(select(func.count()).select_from(models.Line)) == 2


async def test_host_savepoint_rollback_preserves_outer_work(engine: AsyncEngine) -> None:
    """Roll back host and accounting work together inside a host-owned savepoint."""
    ledger_id, accounts = await seeded(engine)
    metadata = MetaData()
    business = Table("host_savepoint_operations", metadata, Column("id", Uuid, primary_key=True))
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    earlier_id, retried_id = uuid4(), uuid4()
    request = helpers.sale(accounts, "nested")
    filters = schemas.ReportFilter(end=date(2026, 12, 31))
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        await session.execute(business.insert().values(id=earlier_id))
        original = await accounting.post(helpers.sale(accounts, "earlier"))

        async def fail_host_savepoint() -> None:
            async with session.begin_nested():
                await session.execute(business.insert().values(id=retried_id))
                await accounting.post(request)
                raise RuntimeError("host savepoint failed")

        with pytest.raises(RuntimeError, match="host savepoint failed"):
            await fail_host_savepoint()
        assert session.in_transaction()
        surviving_operations = await session.scalars(select(business.c.id))
        assert surviving_operations.all() == [earlier_id]
        assert await accounting.journal(filters) == (original,)
        await session.execute(business.insert().values(id=retried_id))
        recovered = await accounting.post(request)
    async with AsyncSession(engine) as session, session.begin():
        assert set(await session.scalars(select(business.c.id))) == {earlier_id, retried_id}
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert {entry.id for entry in await accounting.journal(filters)} == {original.id, recovered.id}
        assert await accounting.post(request) == recovered


async def test_locked_ledger_does_not_block_another_ledger(engine: AsyncEngine) -> None:
    """Commit a posting to another ledger while the first ledger remains locked."""
    locked_id, _ = await seeded(engine)
    ledger_id, accounts = await seeded(engine)

    async def post() -> schemas.Entry:
        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, ledger_id, actor="postgres:accountant")
            return await accounting.post(helpers.sale(accounts))

    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(models.Ledger.id).where(models.Ledger.id == locked_id).with_for_update()) == locked_id
        entry = await asyncio.wait_for(post(), timeout=5)
        assert session.in_transaction()
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert await accounting.journal(schemas.ReportFilter(end=date(2026, 12, 31))) == (entry,)


async def test_cancelled_ledger_lock_wait_requires_host_rollback(engine: AsyncEngine) -> None:
    """Recover from query cancellation by rolling back the host transaction before retry."""
    ledger_id, accounts = await seeded(engine)
    request = helpers.sale(accounts)
    filters = schemas.ReportFilter(end=date(2026, 12, 31))
    async with AsyncSession(engine) as session, session.begin():
        earlier, earlier_accounts = await helpers.setup(session)
        original = await earlier.post(helpers.sale(earlier_accounts))
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        waiter_pid = await session.scalar(text("SELECT pg_backend_pid()"))
        async with AsyncSession(engine) as blocker, blocker.begin():
            blocker_pid = await blocker.scalar(text("SELECT pg_backend_pid()"))
            assert await blocker.scalar(select(models.Ledger.id).where(models.Ledger.id == ledger_id).with_for_update()) == ledger_id
            task = asyncio.create_task(accounting.post(request))
            try:
                async with engine.connect() as observer:

                    async def wait_for_lock() -> None:
                        while blocker_pid not in await observer.scalar(text("SELECT pg_blocking_pids(:pid)"), {"pid": waiter_pid}):
                            pass

                    await asyncio.wait_for(wait_for_lock(), timeout=5)
            finally:
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await asyncio.wait_for(task, timeout=5)
        with pytest.raises(PendingRollbackError):
            await earlier.journal(filters)
        await session.rollback()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(models.Ledger.id).where(models.Ledger.id == earlier.ledger_id)) is None
        assert await session.scalar(select(models.Entry.id).where(models.Entry.id == original.id)) is None
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert await accounting.journal(filters) == ()
        recovered = await accounting.post(request)
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert await accounting.journal(filters) == (recovered,)
        assert await accounting.post(request) == recovered


async def test_concurrent_duplicate_accounts_allow_loser_recovery(engine: AsyncEngine) -> None:
    """Keep one account per code and let the rejected transaction continue."""
    ledger_id, _ = await seeded(engine)
    ready = asyncio.Barrier(2)

    async def create_account() -> schemas.Account:
        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, ledger_id, actor="postgres:accountant")
            await ready.wait()
            try:
                return await accounting.create_account(schemas.AccountConfig(code="Bank"))
            except IntegrityError:
                assert session.in_transaction()
                return await accounting.create_account(schemas.AccountConfig(code="Recovered"))

    accounts = await asyncio.wait_for(asyncio.gather(create_account(), create_account()), timeout=20)
    assert {account.code for account in accounts} == {"Bank", "Recovered"}
    async with AsyncSession(engine) as session, session.begin():
        stored = await session.scalars(select(models.Account).where(models.Account.ledger_id == ledger_id))
        persisted = tuple(stored)
        assert len(persisted) == 4
        by_code = {account.code: account.id for account in persisted}
        for account in accounts:
            assert by_code[account.code] == account.id


async def test_concurrent_conflicting_payloads_have_one_winner(engine: AsyncEngine) -> None:
    """Commit one payload and reject the competing payload without extra rows."""
    ledger_id, accounts = await seeded(engine)
    ready = asyncio.Barrier(2)
    requests = (helpers.sale(accounts, amount="10.01"), helpers.sale(accounts, amount="20.02"))

    async def post(request: schemas.Journal) -> schemas.Entry:
        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, ledger_id, actor="postgres:accountant")
            await ready.wait()
            return await accounting.post(request)

    results = await asyncio.wait_for(asyncio.gather(*(post(request) for request in requests), return_exceptions=True), timeout=20)
    entries = [result for result in results if isinstance(result, schemas.Entry)]
    conflicts = [result for result in results if isinstance(result, exceptions.IdempotencyError)]
    assert len(entries) == 1
    assert len(conflicts) == 1
    winner = entries[0]
    assert winner.postings in tuple(request.postings for request in requests)
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        filters = schemas.ReportFilter(end=date(2026, 12, 31))
        assert await accounting.journal(filters) == (winner,)
        assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
        assert await session.scalar(select(func.count()).select_from(models.Line)) == 2
        cash, sales = await accounting.trial_balance(filters)
        assert cash.debit == sales.credit == winner.postings[0].amount
        assert cash.credit == sales.debit == 0


async def test_failed_flush_preserves_outer_transaction_and_constraints(engine: AsyncEngine) -> None:
    """Reject database-invalid lines and remove partially flushed journals before recovery."""
    ledger_id, accounts = await seeded(engine)
    async with engine.begin() as connection:
        await connection.execute(text("ALTER TABLE bh_lines ADD CONSTRAINT reject_test_units CHECK (units != 13)"))
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        other, other_accounts = await helpers.setup(session)
        entry = await accounting.post(helpers.sale(accounts, "valid"))
        foreign_entry = await other.post(helpers.sale(other_accounts))
        for posting_entry_id, account_id, position, units in (
            (foreign_entry.id, accounts["Cash"], 100, 100),
            (entry.id, other_accounts["Cash"], 100, 100),
            (entry.id, accounts["Cash"], 100, 0),
            (entry.id, accounts["Cash"], 100, 9_000_000_000_000_000_001),
            (entry.id, accounts["Cash"], 100, -9_000_000_000_000_000_001),
            (entry.id, accounts["Cash"], -1, 100),
        ):
            with pytest.raises(IntegrityError):
                async with session.begin_nested():
                    await session.execute(
                        models.Line.__table__.insert().values(
                            entry_id=posting_entry_id, ledger_id=ledger_id, position=position, account_id=account_id, units=units
                        )
                    )
        filters = schemas.ReportFilter(end=date(2026, 12, 31))
        assert await other.journal(filters) == (foreign_entry,)
        assert len((await accounting.journal(filters))[0].postings) == 2
        with pytest.raises(IntegrityError):
            await accounting.post(helpers.sale(accounts, "rejected", amount="0.13"))
        entries = await accounting.journal(filters)
        assert len(entries) == 1
        assert len(entries[0].postings) == 2
        await accounting.post(helpers.sale(accounts, "after-failure"))
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert len(await accounting.journal(filters)) == 2


async def test_schema_cleanup_after_dependent_setup_failure(postgres_url: str) -> None:
    """Remove the real fixture schema when a dependent fixture fails during setup."""
    fixture = conftest.empty_engine.__wrapped__(postgres_url)
    engine = await anext(fixture)
    try:
        async with engine.connect() as connection:
            schema = await connection.scalar(text("SELECT current_schema()"))
        assert schema is not None
        assert schema.startswith("test_")
        with pytest.raises(RuntimeError, match="dependent setup failed"):
            await fixture.athrow(RuntimeError("dependent setup failed"))
        administration = create_async_engine(postgres_url)
        try:
            async with administration.connect() as connection:
                assert not await connection.scalar(
                    text("SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = :schema)"), {"schema": schema}
                )
        finally:
            await administration.dispose()
    finally:
        await fixture.aclose()


async def test_schema_cleanup_after_engine_construction_failure(postgres_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove an already-created schema if its scoped engine cannot be constructed."""
    schema = None

    def fail_scoped_engine(url: str, *, connect_args: dict[str, dict[str, str]] | None = None) -> AsyncEngine:
        nonlocal schema
        if connect_args is not None:
            schema = connect_args["server_settings"]["search_path"]
            raise RuntimeError("scoped engine failed")
        return create_async_engine(url)

    fixture = conftest.empty_engine.__wrapped__(postgres_url)
    try:
        with monkeypatch.context() as patch:
            patch.setattr(conftest, "create_async_engine", fail_scoped_engine)
            with pytest.raises(RuntimeError, match="scoped engine failed"):
                await anext(fixture)
        assert schema is not None
        administration = create_async_engine(postgres_url)
        try:
            async with administration.connect() as connection:
                assert not await connection.scalar(
                    text("SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = :schema)"), {"schema": schema}
                )
        finally:
            await administration.dispose()
    finally:
        await fixture.aclose()


async def test_schema_drop_failure_still_disposes_administration(postgres_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Dispose the administration engine even if schema teardown raises."""
    administration = create_async_engine(postgres_url)
    disposed = False
    schema = None

    def mark_disposed(engine: Engine) -> None:
        nonlocal disposed
        disposed = True

    def fail_drop(connection: Connection, cursor: object, statement: str, parameters: object, context: object, executemany: bool) -> None:
        if statement.startswith("DROP SCHEMA"):
            raise RuntimeError("schema drop failed")

    def fixture_engine(url: str, *, connect_args: dict[str, dict[str, str]] | None = None) -> AsyncEngine:
        if connect_args is None:
            return administration
        return create_async_engine(url, connect_args=connect_args)

    event.listen(administration.sync_engine, "engine_disposed", mark_disposed)
    event.listen(administration.sync_engine, "before_cursor_execute", fail_drop)
    fixture = conftest.empty_engine.__wrapped__(postgres_url)
    try:
        with monkeypatch.context() as patch:
            patch.setattr(conftest, "create_async_engine", fixture_engine)
            engine = await anext(fixture)
        async with engine.connect() as connection:
            schema = await connection.scalar(text("SELECT current_schema()"))
        assert schema is not None
        assert schema.startswith("test_")
        with pytest.raises(RuntimeError, match="schema drop failed"):
            await fixture.aclose()
        assert disposed
    finally:
        event.remove(administration.sync_engine, "before_cursor_execute", fail_drop)
        try:
            await fixture.aclose()
            if schema is not None:
                async with administration.begin() as connection:
                    await connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        finally:
            await administration.dispose()
