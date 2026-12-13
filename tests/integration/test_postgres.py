import pytest
import asyncio
from uuid import UUID, uuid4
from tests import helpers, conftest
from decimal import Decimal
from ezstorages import Accounting, models, schemas, exceptions
from sqlalchemy import Uuid, Table, Column, Integer, MetaData, func, text, select
from sqlalchemy.exc import IntegrityError, PendingRollbackError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine


async def seeded(engine: AsyncEngine) -> tuple[UUID, dict[str, UUID]]:
    """Commit a ledger for use by concurrent sessions.

    Returns:
        The shared ledger ID and account IDs keyed by code.

    """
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

    workers = 8
    repeated = await asyncio.wait_for(asyncio.gather(*(post("same") for _ in range(workers))), timeout=20)
    assert len(set(repeated)) == 1
    unique = await asyncio.wait_for(asyncio.gather(*(post(f"unique:{index}") for index in range(workers))), timeout=20)
    assert len(set(unique)) == workers
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        trial = await accounting.trial_balance()
        assert trial[0].debit == trial[1].credit == Decimal("90.09")
        assert trial[0].credit == trial[1].debit == 0
        assert len(await accounting.journal()) == workers + 1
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
            msg = "business failure"
            raise RuntimeError(msg)

    with pytest.raises(RuntimeError, match="business failure"):
        await fail_host_transaction()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 0
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert not await accounting.journal()
        await session.execute(business.insert().values(id=operation_id, amount=1001))
        recovered = await accounting.post(request)
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 1
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert await accounting.journal() == (recovered,)
        assert await accounting.post(request) == recovered
        assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
        assert await session.scalar(select(func.count()).select_from(models.Line)) == len(request.postings)


async def test_host_savepoint_rollback_preserves_outer_work(engine: AsyncEngine) -> None:
    """Roll back host and accounting work together inside a host-owned savepoint."""
    ledger_id, accounts = await seeded(engine)
    metadata = MetaData()
    business = Table("host_savepoint_operations", metadata, Column("id", Uuid, primary_key=True))
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    earlier_id, retried_id = uuid4(), uuid4()
    request = helpers.sale(accounts, "nested")
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        await session.execute(business.insert().values(id=earlier_id))
        original = await accounting.post(helpers.sale(accounts, "earlier"))

        async def fail_host_savepoint() -> None:
            async with session.begin_nested():
                await session.execute(business.insert().values(id=retried_id))
                await accounting.post(request)
                msg = "host savepoint failed"
                raise RuntimeError(msg)

        with pytest.raises(RuntimeError, match="host savepoint failed"):
            await fail_host_savepoint()
        assert session.in_transaction()
        surviving_operations = await session.scalars(select(business.c.id))
        assert surviving_operations.all() == [earlier_id]
        assert await accounting.journal() == (original,)
        await session.execute(business.insert().values(id=retried_id))
        recovered = await accounting.post(request)
    async with AsyncSession(engine) as session, session.begin():
        assert set(await session.scalars(select(business.c.id))) == {earlier_id, retried_id}
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert {entry.id for entry in await accounting.journal()} == {original.id, recovered.id}
        assert await accounting.post(request) == recovered


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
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
        assert await accounting.journal() == (entry,)


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
async def test_cancelled_ledger_lock_wait_requires_host_rollback(engine: AsyncEngine) -> None:
    """Recover from query cancellation by rolling back the host transaction before retry."""
    ledger_id, accounts = await seeded(engine)
    request = helpers.sale(accounts)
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
            await earlier.journal()
        await session.rollback()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(models.Ledger.id).where(models.Ledger.id == earlier.ledger_id)) is None
        assert await session.scalar(select(models.Entry.id).where(models.Entry.id == original.id)) is None
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert await accounting.journal() == ()
        recovered = await accounting.post(request)
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert await accounting.journal() == (recovered,)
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
                return await accounting.create_account(code="Bank")
            except IntegrityError:
                assert session.in_transaction()
                return await accounting.create_account(code="Recovered")

    accounts = await asyncio.wait_for(asyncio.gather(create_account(), create_account()), timeout=20)
    assert {account.code for account in accounts} == {"Bank", "Recovered"}
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        by_code = {account.code: account.id for account in await accounting.chart()}
        assert set(by_code) == {"Cash", "Sales", "Bank", "Recovered"}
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
        assert await accounting.journal() == (winner,)
        assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
        assert await session.scalar(select(func.count()).select_from(models.Line)) == len(winner.postings)
        cash, sales = await accounting.trial_balance()
        assert cash.debit == sales.credit == winner.postings[0].amount
        assert cash.credit == sales.debit == 0


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
async def test_failed_flush_preserves_outer_transaction(engine: AsyncEngine) -> None:
    """Remove partially flushed journals before recovery."""
    ledger_id, accounts = await seeded(engine)
    async with engine.begin() as connection:
        await connection.execute(text("ALTER TABLE bh_lines ADD CONSTRAINT reject_test_units CHECK (units != 13)"))
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        entry = await accounting.post(helpers.sale(accounts, "valid"))
        with pytest.raises(IntegrityError):
            await accounting.post(helpers.sale(accounts, "rejected", amount="0.13"))
        assert await accounting.journal() == (entry,)
        recovered = await accounting.post(helpers.sale(accounts, "rejected"))
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, ledger_id, actor="postgres:accountant")
        assert {item.id for item in await accounting.journal()} == {entry.id, recovered.id}


async def test_schema_cleanup_after_dependent_setup_failure(postgres_url: str) -> None:
    """Remove the real fixture schema when a dependent fixture fails during setup."""
    schema = None

    async def fail_setup() -> None:
        nonlocal schema
        async with conftest.postgres_engine(postgres_url) as engine, engine.connect() as connection:
            schema = await connection.scalar(text("SELECT current_schema()"))
            msg = "dependent setup failed"
            raise RuntimeError(msg)

    with pytest.raises(RuntimeError, match="dependent setup failed"):
        await fail_setup()
    assert schema is not None
    assert schema.startswith("test_")
    administration = create_async_engine(postgres_url)
    try:
        async with administration.connect() as connection:
            assert not await connection.scalar(
                text("SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = :schema)"),
                {"schema": schema},
            )
    finally:
        await administration.dispose()
