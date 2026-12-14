import sqlite3
from decimal import Decimal
from datetime import date
from contextlib import closing
from ezstorages import schemas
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


def sale(key: str = "sale", amount: Decimal | str = "10.01") -> schemas.Journal:
    """Describe a cash sale shared by posting and transaction tests.

    Returns:
        A journal debiting Cash and crediting Sales.

    """
    return schemas.Journal(
        key=key,
        date=date(2026, 1, 1),
        description="Sale",
        postings=(
            schemas.Posting(account="Cash", amount=amount),
            schemas.Posting(account="Sales", amount=Decimal(amount).copy_negate()),
        ),
    )
