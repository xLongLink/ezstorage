import sqlite3
from uuid import UUID, uuid4
from typing import TypedDict
from datetime import date
from contextlib import closing
from sqlalchemy import Engine, Connection, event
from sqlalchemy.pool import ConnectionPoolEntry
from sqlalchemy.dialects.sqlite.aiosqlite import AsyncAdapt_aiosqlite_connection


def configure_sqlite(engine: Engine) -> None:
    """Enable foreign keys and explicit transactions on test connections."""

    @event.listens_for(engine, "connect")
    def configure(connection: sqlite3.Connection | AsyncAdapt_aiosqlite_connection, _record: ConnectionPoolEntry) -> None:
        connection.isolation_level = None
        with closing(connection.cursor()) as cursor:
            cursor.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine, "begin")
    def begin(connection: Connection) -> None:
        connection.exec_driver_sql("BEGIN")


class Sale(TypedDict):
    """Arguments for a cash sale."""

    id: UUID
    date: date
    description: str
    postings: tuple[tuple[str, int], ...]


def sale(event_id: UUID | None = None, amount: int = 1001) -> Sale:
    """Describe a cash sale shared by posting and transaction tests.

    Returns:
        A journal debiting Cash and crediting Sales.

    """
    return Sale(id=event_id or uuid4(), date=date(2026, 1, 1), description="Sale", postings=(("Cash", amount), ("Sales", -amount)))
