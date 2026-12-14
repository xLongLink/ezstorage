import pytest
from uuid import uuid4
from tests import helpers
from pathlib import Path
from datetime import UTC
from sqlmodel import SQLModel
from ezstorages import models
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine


async def test_accounting_only_rollback(engine: AsyncEngine) -> None:
    """Never let a released accounting savepoint commit the host transaction."""
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session)
        await accounting.post(**helpers.sale())
        await session.rollback()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(models.Entry.id)) is None


@pytest.mark.parametrize("backend", ["sqlite"], indirect=True)
async def test_sqlite_reader_does_not_reserve_writer(engine: AsyncEngine) -> None:
    """Allow a writer beside a reader without exposing uncommitted entries."""
    async with AsyncSession(engine) as reader, reader.begin():
        books = Accounting(reader)
        assert not await books.journal()
        async with AsyncSession(engine) as writer, writer.begin():
            other = Accounting(writer)
            await other.post(**helpers.sale())
            assert not await books.journal()
            await writer.rollback()
    async with AsyncSession(engine) as session, session.begin():
        books = Accounting(session)
        entry = await books.post(**helpers.sale(amount=2_000))
        assert await books.journal() == (entry,)


async def test_host_sqlite_outer_rollback(tmp_path: Path) -> None:
    """Keep accounting savepoints inside the host's SQLite transaction."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'host.db'}")
    try:
        async with engine.begin() as connection:
            await connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session)
            await accounting.post(**helpers.sale())
            connection = await session.connection()
            assert (await connection.exec_driver_sql("PRAGMA foreign_keys")).scalar_one() == 1
            await session.rollback()
        async with AsyncSession(engine) as session, session.begin():
            assert await session.scalar(select(models.Entry.id)) is None
            connection = await session.connection()
            await connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            await connection.exec_driver_sql("CREATE TEMP TABLE host_work (id INTEGER)")
            await connection.exec_driver_sql("INSERT INTO host_work VALUES (1)")
            accounting = Accounting(session)
            with pytest.raises(ValueError, match="foreign_keys"):
                await accounting.post(**helpers.sale())
            assert (await connection.exec_driver_sql("SELECT id FROM host_work")).scalar_one() == 1
    finally:
        await engine.dispose()


async def test_utc_round_trip_and_posting_constraints(engine: AsyncEngine) -> None:
    """Restore UTC after reconnect and reject invalid direct posting writes."""
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session)
        original = await accounting.post(**helpers.sale())
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session)
        restored = (await accounting.journal())[0]
        assert restored == original
        assert restored.postings[0].amount == original.postings[0].amount
        restored.postings[0].amount = 1
        assert (await accounting.journal())[0].postings[0].amount == original.postings[0].amount
        assert restored.recorded_at.tzinfo is UTC
        cash = "Cash"
        for entry_id, account, position, units in (
            (original.id, "", 99, 100),
            (uuid4(), cash, 99, 100),
            (original.id, cash, -1, 100),
            (original.id, cash, 99, 0),
            (original.id, cash, 99, 9_000_000_000_000_000_001),
            (original.id, cash, 99, -9_000_000_000_000_000_001),
        ):
            with pytest.raises(IntegrityError):
                async with session.begin_nested():
                    await session.execute(
                        models.Posting.__table__.insert().values(
                            entry_id=entry_id,
                            position=position,
                            account=account,
                            units=units,
                        ),
                    )
        assert await accounting.journal() == (original,)
