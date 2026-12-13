from typing import TYPE_CHECKING, cast
from sqlalchemy import event
from sqlalchemy.pool import ConnectionPoolEntry
from sqlalchemy.engine import URL, Connection
from ezstorages.exceptions import AccountingError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.dialects.sqlite.aiosqlite import AsyncAdapt_aiosqlite_connection

if TYPE_CHECKING:
    import aiosqlite


def create_engine(url: str | URL, **options: object) -> AsyncEngine:
    """Configure database access for accounting.

    Returns:
        An async engine with foreign keys and explicit outer transactions on SQLite.

    """
    engine = create_async_engine(url, **options)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine.sync_engine, "connect")
        def configure(connection: AsyncAdapt_aiosqlite_connection, _record: ConnectionPoolEntry) -> None:
            connection.isolation_level = None
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.close()

        @event.listens_for(engine.sync_engine, "begin")
        def begin(connection: Connection) -> None:
            connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine


async def prepare_write(session: AsyncSession) -> None:
    """Prevent SQLite legacy savepoints from committing outside the host transaction.

    Raises:
        AccountingError: SQLite foreign keys are disabled in an active transaction.

    """
    if session.get_bind().dialect.name != "sqlite":
        return
    connection = await session.connection()
    raw = await connection.get_raw_connection()
    driver = cast("aiosqlite.Connection", raw.driver_connection)
    if not driver.in_transaction:
        await connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        await connection.exec_driver_sql("BEGIN IMMEDIATE")
        return
    foreign_keys = await connection.exec_driver_sql("PRAGMA foreign_keys")
    if not foreign_keys.scalar():
        msg = "Enable SQLite foreign_keys on every connection before beginning host transactions"
        raise AccountingError(msg)
