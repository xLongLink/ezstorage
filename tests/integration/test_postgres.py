import pytest
import asyncio
from uuid import UUID, uuid4
from tests import helpers, conftest
from decimal import Decimal
from ezstorages import models
from sqlalchemy import Uuid, Table, Column, Integer, MetaData, func, text, select
from sqlalchemy.exc import IntegrityError, PendingRollbackError
from ezstorages.asyncio import Ledger
from sqlmodel.ext.asyncio import session as sqlmodel
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine


async def test_overlapping_period_closes(engine: AsyncEngine) -> None:
    """Only one overlapping lock may commit, even on an empty ledger."""
    ready = asyncio.Barrier(2)
    day = helpers.sale()["date"]

    async def close(end: int) -> models.ClosedPeriod | None:
        async with AsyncSession(engine) as session, session.begin():
            ledger = Ledger(session)
            await ready.wait()
            try:
                return await ledger.close_period(day.replace(day=end - 1), day.replace(day=end))
            except ValueError as error:
                if "overlaps" not in str(error):
                    raise
                return None

    results = await asyncio.wait_for(asyncio.gather(close(2), close(3)), timeout=20)
    assert results.count(None) == 1
    async with AsyncSession(engine) as session, session.begin():
        assert await Ledger(session).closed_periods() == tuple(period for period in results if period)


async def test_concurrent_posting_and_idempotency(engine: AsyncEngine) -> None:
    """Serialize concurrent retries without duplicating entries or losing independent writes."""

    async def post(event_id: UUID) -> UUID:
        async with AsyncSession(engine) as session, session.begin():
            ledger = Ledger(session)
            return (await ledger.post(**helpers.sale(event_id))).id

    workers = 8
    shared_id = uuid4()
    repeated = await asyncio.wait_for(asyncio.gather(*(post(shared_id) for _ in range(workers))), timeout=20)
    assert set(repeated) == {shared_id}
    unique = await asyncio.wait_for(asyncio.gather(*(post(uuid4()) for _ in range(workers))), timeout=20)
    assert len(set(unique)) == workers
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        trial = await ledger.balance()
        assert trial[0].debit == trial[1].credit == (workers + 1) * Decimal("10.01")
        assert trial[0].credit == trial[1].debit == 0
        assert len(await ledger.journal()) == workers + 1
        with pytest.raises(ValueError, match="Entry ID"):
            await ledger.post(**(helpers.sale(shared_id) | {"description": "Changed"}))


async def test_business_and_accounting_rollback_together(engine: AsyncEngine) -> None:
    """Commit or roll back host business records and accounting entries together."""
    metadata = MetaData()
    business = Table("host_operations", metadata, Column("id", Uuid, primary_key=True), Column("amount", Integer))
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    operation_id = uuid4()
    request = helpers.sale(operation_id)

    async def fail_host_transaction() -> None:
        async with sqlmodel.AsyncSession(engine) as session:
            assert await session.scalar(select(business.c.id)) is None
            await session.exec(business.insert().values(id=operation_id, amount=1001))
            ledger = Ledger(session)
            await ledger.post(**request)
            assert session.in_transaction()
            msg = "business failure"
            raise RuntimeError(msg)

    with pytest.raises(RuntimeError, match="business failure"):
        await fail_host_transaction()
    async with sqlmodel.AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 0
        ledger = Ledger(session)
        assert not await ledger.journal()
        await session.exec(business.insert().values(id=operation_id, amount=1001))
        recovered = await ledger.post(**request)
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 1
        ledger = Ledger(session)
        assert await ledger.entry(operation_id) == recovered
        assert await ledger.post(**request) == recovered
        assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
        assert await session.scalar(select(func.count()).select_from(models.Posting)) == len(request["postings"])


async def test_host_savepoint_rollback_preserves_outer_work(engine: AsyncEngine) -> None:
    """Roll back host and accounting work together inside a host-owned savepoint."""
    metadata = MetaData()
    business = Table("host_savepoint_operations", metadata, Column("id", Uuid, primary_key=True))
    async with engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    earlier_id, retried_id = uuid4(), uuid4()
    request = helpers.sale(retried_id)
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        await session.execute(business.insert().values(id=earlier_id))
        original = await ledger.post(**helpers.sale(earlier_id))

        async def fail_host_savepoint() -> None:
            async with session.begin_nested():
                await session.execute(business.insert().values(id=retried_id))
                await ledger.post(**request)
                msg = "host savepoint failed"
                raise RuntimeError(msg)

        with pytest.raises(RuntimeError, match="host savepoint failed"):
            await fail_host_savepoint()
        assert session.in_transaction()
        surviving_operations = await session.scalars(select(business.c.id))
        assert surviving_operations.all() == [earlier_id]
        assert await ledger.journal() == (original,)
        await session.execute(business.insert().values(id=retried_id))
        recovered = await ledger.post(**request)
    async with AsyncSession(engine) as session, session.begin():
        assert set(await session.scalars(select(business.c.id))) == {earlier_id, retried_id}
        ledger = Ledger(session)
        assert {entry.id for entry in await ledger.journal()} == {original.id, recovered.id}
        assert await ledger.post(**request) == recovered


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
async def test_stale_snapshot_cannot_post_after_close(engine: AsyncEngine) -> None:
    """Reject writes when a host transaction cannot see a committed close."""
    request = helpers.sale()
    day = request["date"]
    async with AsyncSession(engine) as writer, writer.begin():
        await writer.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        ledger = Ledger(writer)
        assert await ledger.closed_periods() == ()
        async with AsyncSession(engine) as closer, closer.begin():
            await Ledger(closer).close_period(day, day)
        with pytest.raises(ValueError, match="READ COMMITTED"):
            await ledger.post(**request)
    async with AsyncSession(engine) as reader, reader.begin():
        assert await Ledger(reader).journal() == ()


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
async def test_append_only_role(engine: AsyncEngine) -> None:
    """Post, reverse and close without granting permission to change history."""
    async with AsyncSession(engine) as session, session.begin():
        await session.execute(text("CREATE ROLE ledger_writer"))
        await session.execute(text("DO $$ BEGIN EXECUTE format('GRANT USAGE ON SCHEMA %I TO ledger_writer', current_schema()); END $$"))
        await session.execute(
            text("GRANT SELECT, INSERT ON accounting_entries, accounting_postings, accounting_closed_periods TO ledger_writer"),
        )
        await session.execute(text("SET LOCAL ROLE ledger_writer"))
        ledger = Ledger(session)
        entry = await ledger.post(**helpers.sale())
        await ledger.reverse(entry.id, date=entry.date, id=uuid4(), description="Cancel")
        await ledger.close_period(entry.date, entry.date)
        assert await ledger.balance("Cash") == 0
        await session.rollback()


async def _wait_for_lock(engine: AsyncEngine, blocker_pid: int, waiter_pid: int) -> None:
    async with engine.connect() as observer, asyncio.timeout(5):
        while blocker_pid not in await observer.scalar(text("SELECT pg_blocking_pids(:pid)"), {"pid": waiter_pid}):
            pass


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
async def test_post_waits_for_period_close(engine: AsyncEngine) -> None:
    """Recheck the closed date after waiting, while still accepting an identical retry."""
    request = helpers.sale()
    async with AsyncSession(engine) as writer, writer.begin():
        ledger = Ledger(writer)
        waiter_pid = await writer.scalar(text("SELECT pg_backend_pid()"))
        async with AsyncSession(engine) as closer, closer.begin():
            blocker_pid = await closer.scalar(text("SELECT pg_backend_pid()"))
            closing = Ledger(closer)
            original = await closing.post(**request)
            await closing.close_period(request["date"], request["date"])
            task = asyncio.create_task(ledger.post(**helpers.sale()))
            await _wait_for_lock(engine, blocker_pid, waiter_pid)
        with pytest.raises(ValueError, match="closed period"):
            await asyncio.wait_for(task, timeout=5)
        assert await ledger.post(**request) == original
        assert await ledger.journal() == (original,)


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
async def test_cancelled_ledger_lock_wait_requires_host_rollback(engine: AsyncEngine) -> None:
    """Recover from query cancellation by rolling back the host transaction before retry."""
    request = helpers.sale()
    async with AsyncSession(engine) as session, session.begin():
        await session.execute(text("CREATE TABLE pending_work (id INTEGER)"))
        ledger = Ledger(session)
        waiter_pid = await session.scalar(text("SELECT pg_backend_pid()"))
        async with AsyncSession(engine) as blocker, blocker.begin():
            blocker_pid = await blocker.scalar(text("SELECT pg_backend_pid()"))
            await Ledger(blocker).close_period(request["date"], request["date"])
            task = asyncio.create_task(ledger.post(**request))
            try:
                await _wait_for_lock(engine, blocker_pid, waiter_pid)
            finally:
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await asyncio.wait_for(task, timeout=5)
            await blocker.rollback()
        with pytest.raises(PendingRollbackError):
            await ledger.journal()
        await session.rollback()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(text("SELECT to_regclass('pending_work')")) is None
        ledger = Ledger(session)
        assert await ledger.journal() == ()
        recovered = await ledger.post(**request)
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        assert await ledger.journal() == (recovered,)
        assert await ledger.post(**request) == recovered


async def test_concurrent_conflicting_payloads_have_one_winner(engine: AsyncEngine) -> None:
    """Commit one payload and reject the competing payload without extra rows."""
    ready = asyncio.Barrier(2)
    event_id = uuid4()
    requests = (helpers.sale(event_id, amount=1_001), helpers.sale(event_id, amount=2_002))

    async def post(request: helpers.Sale) -> models.Entry:
        async with AsyncSession(engine) as session, session.begin():
            ledger = Ledger(session)
            await ready.wait()
            return await ledger.post(**request)

    results = await asyncio.wait_for(asyncio.gather(*(post(request) for request in requests), return_exceptions=True), timeout=20)
    entries = [result for result in results if isinstance(result, models.Entry)]
    conflicts = [result for result in results if isinstance(result, ValueError) and "Entry ID" in str(result)]
    assert len(entries) == 1
    assert len(conflicts) == 1
    winner = entries[0]
    assert winner.postings[0].amount in {1_001, 2_002}
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        assert await ledger.journal() == (winner,)
        assert await session.scalar(select(func.count()).select_from(models.Entry)) == 1
        assert await session.scalar(select(func.count()).select_from(models.Posting)) == len(winner.postings)
        cash, sales = await ledger.balance()
        assert cash.debit == sales.credit == Decimal(winner.postings[0].amount) / 100
        assert cash.credit == sales.debit == 0


@pytest.mark.parametrize("backend", ["postgresql"], indirect=True)
async def test_failed_line_insert_preserves_outer_transaction(engine: AsyncEngine) -> None:
    """Remove partially inserted journals before recovery."""
    async with engine.begin() as connection:
        await connection.execute(text("ALTER TABLE accounting_postings ADD CONSTRAINT reject_test_units CHECK (units != 13)"))
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        rejected_id = uuid4()
        entry = await ledger.post(**helpers.sale())
        with pytest.raises(IntegrityError):
            await ledger.post(**helpers.sale(rejected_id, amount=13))
        assert await ledger.journal() == (entry,)
        recovered = await ledger.post(**helpers.sale(rejected_id))
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        assert {item.id for item in await ledger.journal()} == {entry.id, recovered.id}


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
