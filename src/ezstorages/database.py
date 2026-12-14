import sqlite3
import sqlalchemy
from contextlib import closing
from sqlalchemy import event
from sqlalchemy.ext import asyncio
from sqlalchemy.pool import ConnectionPoolEntry
from sqlalchemy.engine import URL, Engine, Connection
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.dialects.sqlite.aiosqlite import AsyncAdapt_aiosqlite_connection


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
