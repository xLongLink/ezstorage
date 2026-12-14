import sqlite3
import sqlalchemy
from typing import TYPE_CHECKING, cast
from contextlib import closing
from ezstorages import models
from sqlalchemy import event, false, update
from sqlalchemy.ext import asyncio
from sqlalchemy.orm import Session
from sqlalchemy.pool import ConnectionPoolEntry
from sqlalchemy.engine import URL, Engine, Connection
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.dialects.sqlite.aiosqlite import AsyncAdapt_aiosqlite_connection

if TYPE_CHECKING:
    import aiosqlite


def create_engine(url: str | URL, **options: object) -> Engine:
    """Configure synchronous database access for accounting.

    Returns:
        An engine with foreign keys and explicit outer transactions on SQLite.

    """
    engine = sqlalchemy.create_engine(url, **options)
    _configure(engine)
    return engine


def create_async_engine(url: str | URL, **options: object) -> AsyncEngine:
    """Configure database access for accounting.

    Returns:
        An async engine with foreign keys and explicit outer transactions on SQLite.

    """
    engine = asyncio.create_async_engine(url, **options)
    _configure(engine.sync_engine)
    return engine


def _configure(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def configure(connection: sqlite3.Connection | AsyncAdapt_aiosqlite_connection, _record: ConnectionPoolEntry) -> None:
        connection.isolation_level = None
        with closing(connection.cursor()) as cursor:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=30000")

    @event.listens_for(engine, "begin")
    def begin(connection: Connection) -> None:
        connection.exec_driver_sql("BEGIN")


def prepare_write(session: Session) -> None:
    """Prevent SQLite legacy savepoints from committing outside the host transaction.

    Raises:
        ValueError: SQLite foreign keys are disabled in an active transaction.

    """
    if session.get_bind().dialect.name != "sqlite":
        return
    connection = session.connection()
    driver = cast("sqlite3.Connection | aiosqlite.Connection", connection.connection.driver_connection)
    if not driver.in_transaction:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        return
    foreign_keys = connection.exec_driver_sql("PRAGMA foreign_keys")
    if not foreign_keys.scalar():
        msg = "Enable SQLite foreign_keys on every connection before beginning host transactions"
        raise ValueError(msg)
    # Reserve the writer before reading ledger state without changing any rows.
    connection.execute(update(models.ClosedPeriod).where(false()).values(start=models.ClosedPeriod.start))
