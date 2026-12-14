import sqlite3
from contextlib import closing
from sqlalchemy import Engine, Connection, event
from sqlalchemy.pool import ConnectionPoolEntry
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.dialects.sqlite.aiosqlite import AsyncAdapt_aiosqlite_connection


def _connect(connection: sqlite3.Connection | AsyncAdapt_aiosqlite_connection, _record: ConnectionPoolEntry) -> None:
    connection.isolation_level = None
    with closing(connection.cursor()) as cursor:
        cursor.execute("PRAGMA foreign_keys=ON")


def _begin(connection: Connection) -> None:
    connection.exec_driver_sql("BEGIN")


def configure(engine: Engine | AsyncEngine) -> None:
    """Enable SQLite foreign keys and explicit transactions before the first connection.

    Raises:
        ValueError: The engine does not use SQLite.

    """
    target = engine.sync_engine if isinstance(engine, AsyncEngine) else engine
    if target.dialect.name != "sqlite":
        msg = "Expected a SQLite engine"
        raise ValueError(msg)
    event.listen(target, "connect", _connect)
    event.listen(target, "begin", _begin)
