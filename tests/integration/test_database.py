import pytest
from uuid import uuid4
from tests import helpers
from pathlib import Path
from datetime import UTC
from ezstorages import models
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine


async def test_accounting_only_rollback(engine: AsyncEngine) -> None:
    """Never let a released accounting savepoint commit the host transaction."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        await accounting.post(helpers.sale(accounts))
        await session.rollback()
    async with AsyncSession(engine) as session, session.begin():
        assert await session.scalar(select(models.Settings.singleton)) is None
        assert await session.scalar(select(models.Entry.id)) is None


@pytest.mark.parametrize("backend", ["sqlite"], indirect=True)
async def test_sqlite_reader_does_not_reserve_writer(engine: AsyncEngine) -> None:
    """Allow a writer beside a reader without exposing uncommitted entries."""
    async with AsyncSession(engine) as session, session.begin():
        _, accounts = await helpers.setup(session)
    async with AsyncSession(engine) as reader, reader.begin():
        books = Accounting(reader, actor="reader")
        assert not await books.journal()
        async with AsyncSession(engine) as writer, writer.begin():
            other = Accounting(writer, actor="writer")
            await other.post(helpers.sale(accounts))
            assert not await books.journal()
            await writer.rollback()
    async with AsyncSession(engine) as session, session.begin():
        books = Accounting(session, actor="writer")
        entry = await books.post(helpers.sale(accounts, amount="20"))
        assert await books.journal() == (entry,)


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
            assert await session.scalar(select(models.Settings.singleton)) is None
            assert await session.scalar(select(models.Entry.id)) is None
            settings = models.Settings()
            connection = await session.connection()
            await connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            session.add(settings)
            await session.flush()
            accounting = Accounting(session, actor="test:accountant")
            with pytest.raises(ValueError, match="foreign_keys"):
                await accounting.initialize()
            assert await session.scalar(select(models.Settings.singleton)) == settings.singleton
    finally:
        await engine.dispose()


async def test_utc_round_trip_and_line_constraints(engine: AsyncEngine) -> None:
    """Restore UTC after reconnect and reject invalid direct line writes."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        original = await accounting.post(helpers.sale(accounts))
    async with AsyncSession(engine) as session, session.begin():
        accounting = Accounting(session, actor="test:accountant")
        restored = (await accounting.journal())[0]
        assert restored == original
        assert restored.recorded_at.tzinfo is UTC
        cash = accounts["Cash"]
        for entry_id, account_id, position, units in (
            (original.id, uuid4(), 99, 100),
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
                            position=position,
                            account_id=account_id,
                            units=units,
                        ),
                    )
        assert await accounting.journal() == (original,)


async def test_foreign_line_constraints(engine: AsyncEngine) -> None:
    """Reject incomplete or inconsistent source amounts even outside the posting API."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await helpers.setup(session)
        original = await accounting.post(helpers.sale(accounts))
        line = models.Line.__table__.insert().values(entry_id=original.id, position=2, account_id=accounts["Cash"])
        for units, currency, foreign in (
            (100, None, 50),
            (100, "EUR", None),
            (100, "EU", 50),
            (100, "eur", 50),
            (100, "U2D", 50),
            (100, "EUR", 0),
            (100, "EUR", -50),
            (-100, "EUR", 50),
            (100, "EUR", 9_000_000_000_000_000_001),
        ):
            with pytest.raises(IntegrityError, match="ck_bh_lines_foreign_amount"):
                async with session.begin_nested():
                    await session.execute(line.values(units=units, currency=currency, foreign_units=foreign))
        assert await accounting.journal() == (original,)
