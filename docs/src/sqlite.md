# SQLite

Use SQLite for a local file or a temporary database. The accounting lessons use a file so each script can read earlier entries. The async examples use separate in-memory databases so each starts with empty books.

Use Python 3.12 or later. Choose the driver for your application:

| API | Install | Session |
| --- | --- | --- |
| [Synchronous](#synchronous) | `python -m pip install ezstorages` | `Session` |
| [Asynchronous](#asynchronous) | `python -m pip install "ezstorages[aiosqlite]"` | `AsyncSession` |

## Connection settings

Save this code as `sqlite_setup.py`. Both drivers need foreign key checks on every connection. Starting the database transaction explicitly lets the host roll back the entire operation, including completed accounting writes.

```python
from contextlib import closing
from sqlalchemy import event


def configure_sqlite(engine):
    @event.listens_for(engine, "connect")
    def configure(connection, _record):
        connection.isolation_level = None
        with closing(connection.cursor()) as cursor:
            cursor.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine, "begin")
    def begin(connection):
        connection.exec_driver_sql("BEGIN")
```

Register these settings before opening the first connection. For a synchronous engine, pass `engine`. For an async engine, pass `engine.sync_engine`.

## Synchronous

For the [accounting lessons](./books#record-a-first-entry), save this as `ledger.py` beside [`sqlite_setup.py`](#connection-settings). Start in a directory without `books.db`. Run all lesson scripts from that directory because the file path is relative to the working directory.

```python
from contextlib import contextmanager
from ezstorages import Accounting
from sqlmodel import SQLModel, Session, create_engine
from sqlite_setup import configure_sqlite


engine = create_engine("sqlite:///./books.db")
configure_sqlite(engine)
SQLModel.metadata.create_all(engine)


@contextmanager
def open_books():
    with Session(engine) as session, session.begin():
        yield Accounting(session)
```

`open_books()` is a helper in your project. Each `with open_books()` block starts a transaction and closes the session on exit. A successful exit commits the changes. An exception leaving the block rolls them back.

`create_all()` creates missing tables for this standalone example. In an existing application, use the host's migrations and pass the existing session to `Accounting`. For a temporary synchronous database, use `sqlite:///:memory:` instead of the file URL.

## Asynchronous

Install `ezstorages[aiosqlite]` and save this as `async_setup.py` beside [`sqlite_setup.py`](#connection-settings). Each `async with example_database() as engine:` block creates a fresh engine and disposes of it on exit.

```python
import ezstorages
from contextlib import asynccontextmanager
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine
from sqlite_setup import configure_sqlite


@asynccontextmanager
async def example_database():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    configure_sqlite(engine.sync_engine)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield engine
    finally:
        await engine.dispose()
```

Importing `ezstorages` registers the accounting tables before `create_all()` runs. For a persistent file, use `sqlite+aiosqlite:///./books.db`. Bind `ezstorages.asyncio.Accounting` to an `AsyncSession` and await each operation.

## Concurrent writes

SQLite allows one writer at a time. Reading balances does not reserve the writer. An accounting write reserves it before checking retry keys and closed periods. Keep read transactions short because they can delay a writer's commit.

If a transaction reads first and cannot upgrade to a writer, SQLite can return `SQLITE_BUSY`. Roll back the host transaction and retry the whole operation with the [same event key](./history#retry-the-same-event).
