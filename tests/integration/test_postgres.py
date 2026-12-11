import pytest
import asyncio
from uuid import UUID, uuid4
from tests import helpers
from decimal import Decimal
from datetime import date
from blackhole import Accounting, models, schemas, exceptions
from sqlalchemy import Uuid, Table, Column, Integer, MetaData, func, text, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

pytestmark = pytest.mark.postgres


async def seeded(engine: AsyncEngine) -> tuple[UUID, dict[str, UUID]]:
    """Commit a ledger so concurrent sessions can operate on the same scope."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        return accounting.ledger_id, accounts


def service(session: AsyncSession, ledger_id: UUID) -> Accounting:
    """Bind the PostgreSQL test actor to its authorized ledger."""
    return Accounting(session, ledger_id, actor="postgres:accountant", grants=frozenset({ledger_id}))


async def test_concurrent_posting_and_idempotency(postgres_engine: AsyncEngine) -> None:
    """Serialize concurrent retries without duplicating entries or losing independent writes."""
    ledger_id, accounts = await seeded(postgres_engine)

    async def post(key: str) -> UUID:
        async with AsyncSession(postgres_engine) as session, session.begin():
            return (await service(session, ledger_id).post(helpers.sale(accounts, key))).id

    repeated = await asyncio.wait_for(asyncio.gather(*(post("same") for _ in range(8))), timeout=20)
    assert len(set(repeated)) == 1
    unique = await asyncio.wait_for(asyncio.gather(*(post(f"unique:{index}") for index in range(8))), timeout=20)
    assert len(set(unique)) == 8
    async with AsyncSession(postgres_engine) as session, session.begin():
        accounting = service(session, ledger_id)
        trial = await accounting.trial_balance(schemas.ReportFilter(end=date(2026, 12, 31)))
        assert trial.debit == trial.credit == Decimal("90.09")
        assert len(await accounting.journal(schemas.ReportFilter(end=date(2026, 12, 31)))) == 9
        with pytest.raises(exceptions.IdempotencyError):
            await accounting.post(helpers.sale(accounts, "same").model_copy(update={"description": "Changed"}))


async def test_concurrent_reversals_append_once(postgres_engine: AsyncEngine) -> None:
    """Serialize competing reversal keys and reject the loser without partial entries."""
    ledger_id, accounts = await seeded(postgres_engine)
    async with AsyncSession(postgres_engine) as session, session.begin():
        original = await service(session, ledger_id).post(helpers.sale(accounts))

    async def reverse(key: str) -> schemas.Entry | exceptions.AccountingError:
        async with AsyncSession(postgres_engine) as session, session.begin():
            try:
                return await service(session, ledger_id).reverse(original.id, date=original.date, key=key, description="Reverse sale")
            except exceptions.AccountingError as error:
                return error

    results = await asyncio.wait_for(asyncio.gather(reverse("first"), reverse("second")), timeout=20)
    successes = [result for result in results if isinstance(result, schemas.Entry)]
    failures = [result for result in results if isinstance(result, exceptions.AccountingError)]
    assert len(successes) == len(failures) == 1
    assert successes[0].reverses_id == original.id
    async with AsyncSession(postgres_engine) as session, session.begin():
        accounting = service(session, ledger_id)
        filters = schemas.ReportFilter(end=original.date)
        assert {entry.id for entry in await accounting.journal(filters)} == {original.id, successes[0].id}
        assert await session.scalar(select(func.count()).select_from(models.Entry)) == 2
        assert all(row.net == 0 for row in (await accounting.trial_balance(filters)).rows)


async def test_deactivation_serializes_with_posting(postgres_engine: AsyncEngine) -> None:
    """Reject posting after another transaction has acquired the account deactivation lock."""
    ledger_id, accounts = await seeded(postgres_engine)
    locked = asyncio.Event()
    posting_started = asyncio.Event()

    async def deactivate() -> None:
        async with AsyncSession(postgres_engine) as session, session.begin():
            loaded = await session.get(models.Account, accounts["Cash"])
            assert loaded is not None
            accounting = service(session, ledger_id)
            await accounting.set_account_active(loaded.id, active=False)
            await accounting.set_account_active(loaded.id, active=False)
            assert loaded.active is False
            locked.set()
            await posting_started.wait()

    async def post() -> None:
        await locked.wait()
        async with AsyncSession(postgres_engine) as session, session.begin():
            posting_started.set()
            with pytest.raises(exceptions.AccountingError, match="must be active"):
                await service(session, ledger_id).post(helpers.sale(accounts, "inactive"))

    await asyncio.wait_for(asyncio.gather(deactivate(), post()), timeout=20)
    async with AsyncSession(postgres_engine) as session, session.begin():
        accounting = service(session, ledger_id)
        filters = schemas.ReportFilter(end=date(2026, 12, 31))
        assert not await accounting.journal(filters)
        report = await accounting.trial_balance(filters.model_copy(update={"account_id": accounts["Cash"]}))
        assert not report.rows[0].account.active


async def test_business_and_accounting_rollback_together(postgres_engine: AsyncEngine) -> None:
    """Commit or roll back host business records and accounting entries together."""
    ledger_id, accounts = await seeded(postgres_engine)
    metadata = MetaData()
    business = Table("host_operations", metadata, Column("id", Uuid, primary_key=True), Column("amount", Integer))
    async with postgres_engine.begin() as connection:
        await connection.run_sync(metadata.create_all)
    operation_id = uuid4()

    async def fail_host_transaction() -> None:
        async with AsyncSession(postgres_engine) as session, session.begin():
            await session.execute(business.insert().values(id=operation_id, amount=1001))
            await service(session, ledger_id).post(helpers.sale(accounts, "rollback"))
            raise RuntimeError("business failure")

    with pytest.raises(RuntimeError, match="business failure"):
        await fail_host_transaction()
    async with AsyncSession(postgres_engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 0
        accounting = service(session, ledger_id)
        assert not await accounting.journal(schemas.ReportFilter(end=date(2026, 12, 31)))
        await session.execute(business.insert().values(id=operation_id, amount=1001))
        await accounting.post(helpers.sale(accounts, "success"))
    async with AsyncSession(postgres_engine) as session, session.begin():
        assert await session.scalar(select(func.count()).select_from(business)) == 1
        assert len(await service(session, ledger_id).journal(schemas.ReportFilter(end=date(2026, 12, 31)))) == 1


async def test_failed_flush_preserves_outer_transaction_and_constraints(postgres_engine: AsyncEngine) -> None:
    """Reject database-invalid lines and remove partially flushed journals before recovery."""
    ledger_id, accounts = await seeded(postgres_engine)
    async with postgres_engine.begin() as connection:
        await connection.execute(text("ALTER TABLE bh_lines ADD CONSTRAINT reject_test_units CHECK (units != 13)"))
    async with AsyncSession(postgres_engine) as session, session.begin():
        accounting = service(session, ledger_id)
        other, other_accounts = await helpers.setup(session)
        entry = await accounting.post(helpers.sale(accounts, "valid"))
        with pytest.raises(IntegrityError):
            async with session.begin_nested():
                await session.execute(
                    models.Line.__table__.insert().values(
                        entry_id=entry.id, ledger_id=ledger_id, position=100, account_id=other_accounts["Cash"], units=100
                    )
                )
        with pytest.raises(IntegrityError):
            async with session.begin_nested():
                await session.execute(
                    models.Line.__table__.insert().values(
                        entry_id=entry.id, ledger_id=ledger_id, position=100, account_id=accounts["Cash"], units=0
                    )
                )
        filters = schemas.ReportFilter(end=date(2026, 12, 31))
        assert not await other.journal(filters)
        assert len((await accounting.journal(filters))[0].postings) == 2
        with pytest.raises(IntegrityError):
            await accounting.post(helpers.sale(accounts, "rejected", amount="0.13"))
        entries = await accounting.journal(filters)
        assert len(entries) == 1
        assert len(entries[0].postings) == 2
        await accounting.post(helpers.sale(accounts, "after-failure"))
    async with AsyncSession(postgres_engine) as session, session.begin():
        assert len(await service(session, ledger_id).journal(filters)) == 2
