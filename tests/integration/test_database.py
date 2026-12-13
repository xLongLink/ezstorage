import pytest
from uuid import uuid4
from tests import helpers
from pathlib import Path
from datetime import UTC
from ezstorages import Accounting, models, exceptions
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine


async def test_accounting_only_rollback(engine: AsyncEngine) -> None:
    """Never let a released accounting savepoint commit the host transaction."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        ledger_id = accounting.ledger_id
        await accounting.post(helpers.sale(accounts))
        await session.rollback()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(models.Ledger.id).where(models.Ledger.id == ledger_id)) is None
        assert await session.scalar(select(models.Entry.id).where(models.Entry.ledger_id == ledger_id)) is None


async def test_unconfigured_sqlite_outer_rollback(tmp_path: Path) -> None:
    """Keep accounting savepoints inside legacy aiosqlite's actual outer transaction."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'host.db'}")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)
        async with AsyncSession(engine) as session, session.begin():
            accounting, accounts = await helpers.setup(session)
            await accounting.post(helpers.sale(accounts))
            await session.rollback()
        async with AsyncSession(engine) as session, session.begin():
            assert await session.scalar(select(models.Ledger.id)) is None
            assert await session.scalar(select(models.Entry.id)) is None
            host_ledger = models.Ledger(id=uuid4())
            connection = await session.connection()
            await connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            session.add(host_ledger)
            await session.flush()
            accounting = Accounting(session, uuid4(), actor="test:accountant")
            with pytest.raises(exceptions.AccountingError, match="foreign_keys"):
                await accounting.create_ledger()
            assert await session.scalar(select(models.Ledger.id)) == host_ledger.id
    finally:
        await engine.dispose()


async def test_utc_round_trip_and_line_constraints(engine: AsyncEngine) -> None:
    """Restore UTC after reconnect and reject invalid direct line writes."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        original = await accounting.post(helpers.sale(accounts))
        other, foreign = await helpers.setup(session)
        foreign_entry = await other.post(helpers.sale(foreign))
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, original.ledger_id, actor="test:accountant")
        restored = (await accounting.journal())[0]
        assert restored == original
        assert restored.recorded_at.tzinfo is UTC
        cash = accounts["Cash"]
        for entry_id, account_id, position, units in (
            (original.id, foreign["Cash"], 99, 100),
            (foreign_entry.id, cash, 99, 100),
            (uuid4(), cash, 99, 100),
            (original.id, cash, -1, 100),
            (original.id, cash, 99, 0),
            (original.id, cash, 99, 9_000_000_000_000_000_001),
            (original.id, cash, 99, -9_000_000_000_000_000_001),
        ):
            with pytest.raises(IntegrityError):
                async with session.begin_nested():
                    await session.execute(
                        models.Line.__table__.insert().values(
                            entry_id=entry_id,
                            ledger_id=original.ledger_id,
                            position=position,
                            account_id=account_id,
                            units=units,
                        ),
                    )
        assert await accounting.journal() == (original,)
