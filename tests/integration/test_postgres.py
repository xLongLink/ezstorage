import pytest
import asyncio
from uuid import UUID, uuid4
from decimal import Decimal
from datetime import date
from blackhole import Accounting, models, schemas, exceptions
from sqlalchemy import Uuid, Table, Column, Integer, MetaData, func, text, select
from sqlalchemy.exc import IntegrityError
from tests.scenarios import canonical
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

pytestmark = pytest.mark.postgres


async def seeded(engine: AsyncEngine) -> tuple[UUID, dict[str, UUID], UUID]:
    """Commit a ledger so concurrent sessions can operate on the same scope."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await canonical.setup(session)
        period = (await accounting.export()).periods[0]
        return accounting.ledger_id, accounts, period.id


def service(session: AsyncSession, ledger_id: UUID) -> Accounting:
    """Bind the PostgreSQL test actor to its authorized ledger."""
    return Accounting(session, ledger_id, actor="postgres:accountant", grants=frozenset({ledger_id}))


def sale(accounts: dict[str, UUID], key: str) -> schemas.Journal:
    """Describe one exact sale shared by concurrency and recovery cases."""
    return schemas.Journal(
        key=key,
        date=date(2026, 1, 1),
        description="Concurrent sale",
        postings=(
            schemas.Posting(account_id=accounts["Cash"], amount="10.01"),
            schemas.Posting(account_id=accounts["Sales"], amount="-10.01"),
        ),
    )


async def test_concurrent_posting_and_idempotency(postgres_engine: AsyncEngine) -> None:
    """Serialize concurrent retries without duplicating entries or losing independent writes."""
    ledger_id, accounts, _ = await seeded(postgres_engine)

    async def post(key: str) -> UUID:
        async with AsyncSession(postgres_engine) as session, session.begin():
            return (await service(session, ledger_id).post(sale(accounts, key))).id

    repeated = await asyncio.gather(*(post("same") for _ in range(8)))
    assert len(set(repeated)) == 1
    unique = await asyncio.gather(*(post(f"unique:{index}") for index in range(8)))
    assert len(set(unique)) == 8
    async with AsyncSession(postgres_engine) as session, session.begin():
        accounting = service(session, ledger_id)
        trial = await accounting.trial_balance(schemas.ReportFilter(end=date(2026, 12, 31)))
        assert trial.debit == trial.credit == Decimal("90.09")
        assert len((await accounting.export()).entries) == 9
        with pytest.raises(exceptions.IdempotencyError):
            await accounting.post(sale(accounts, "same").model_copy(update={"description": "Changed"}))


async def test_close_serializes_with_posting(postgres_engine: AsyncEngine) -> None:
    """Reject posting after another transaction has acquired the closing lock."""
    ledger_id, accounts, period_id = await seeded(postgres_engine)
    locked = asyncio.Event()
    posting_started = asyncio.Event()

    async def close() -> None:
        async with AsyncSession(postgres_engine) as session, session.begin():
            await service(session, ledger_id).close_period(period_id)
            locked.set()
            await posting_started.wait()

    async def post() -> None:
        await locked.wait()
        async with AsyncSession(postgres_engine) as session, session.begin():
            posting_started.set()
            with pytest.raises(exceptions.AccountingError, match="period is closed"):
                await service(session, ledger_id).post(sale(accounts, "closed"))

    await asyncio.wait_for(asyncio.gather(close(), post()), timeout=20)
    async with AsyncSession(postgres_engine) as session, session.begin():
        exported = await service(session, ledger_id).export()
        assert not exported.entries
        assert exported.periods[0].closed_by == "postgres:accountant"


async def test_business_and_accounting_rollback_together(postgres_engine: AsyncEngine) -> None:
    """Commit or roll back host business records and accounting entries together."""
    ledger_id, accounts, _ = await seeded(postgres_engine)
    metadata = MetaData()
    business = Table("host_operations", metadata, Column("id", Uuid, primary_key=True), Column("amount", Integer))
    async with postgres_engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    operation_id = uuid4()

    async def fail_host_transaction() -> None:
        async with AsyncSession(postgres_engine) as session, session.begin():
            await session.execute(business.insert().values(id=operation_id, amount=1001))
            await service(session, ledger_id).post(sale(accounts, "rollback"))
            raise RuntimeError("business failure")

    with pytest.raises(RuntimeError, match="business failure"):
        await fail_host_transaction()
    async with AsyncSession(postgres_engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 0
        accounting = service(session, ledger_id)
        assert not (await accounting.export()).entries
        await session.execute(business.insert().values(id=operation_id, amount=1001))
        await accounting.post(sale(accounts, "success"))
    async with AsyncSession(postgres_engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 1
        assert len((await service(session, ledger_id).export()).entries) == 1


async def test_failed_flush_preserves_outer_transaction_and_constraints(postgres_engine: AsyncEngine) -> None:
    """Reject database-invalid lines and remove partially flushed journals before recovery."""
    ledger_id, accounts, _ = await seeded(postgres_engine)
    async with postgres_engine.begin() as connection:
        await connection.execute(
            text("ALTER TABLE bh_lines ADD CONSTRAINT reject_test_reference CHECK (reference IS DISTINCT FROM 'reject')")
        )
    async with AsyncSession(postgres_engine) as session, session.begin():
        accounting = service(session, ledger_id)
        other, other_accounts = await canonical.setup(session)
        entry = await accounting.post(sale(accounts, "valid"))
        with pytest.raises(IntegrityError):
            async with session.begin_nested():
                await session.execute(
                    models.Line.__table__.insert().values(
                        entry_id=entry.id, ledger_id=ledger_id, position=100, account_id=other_accounts["Cash"], units=100, dimensions={}
                    )
                )
        with pytest.raises(IntegrityError):
            async with session.begin_nested():
                await session.execute(
                    models.Line.__table__.insert().values(
                        entry_id=entry.id, ledger_id=ledger_id, position=100, account_id=accounts["Cash"], units=0, dimensions={}
                    )
                )
        assert not (await other.export()).entries
        assert len((await accounting.export()).entries[0].postings) == 2
        request = sale(accounts, "rejected")
        with pytest.raises(IntegrityError):
            await accounting.post(
                request.model_copy(
                    update={"postings": (request.postings[0], request.postings[1].model_copy(update={"reference": "reject"}))}
                )
            )
        exported = await accounting.export()
        assert len(exported.entries) == 1
        assert len(exported.entries[0].postings) == 2
        await accounting.post(sale(accounts, "after-failure"))
    async with AsyncSession(postgres_engine) as session, session.begin():
        assert len((await service(session, ledger_id).export()).entries) == 2


async def test_postgres_canonical_reports(postgres_engine: AsyncEngine) -> None:
    """Run canonical financial-report assertions against real PostgreSQL persistence."""
    from tests.integration.test_accounting import test_business_statements_history_dimensions_and_export

    async with AsyncSession(postgres_engine) as session, session.begin():
        await test_business_statements_history_dimensions_and_export(session)
