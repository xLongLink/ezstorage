# SQLite

Python 3.12+. The lessons share a local file; each async example starts with empty books.

| API | Install | Session |
| --- | --- | --- |
| [Synchronous](#synchronous) | `python -m pip install ezstorages` | `Session` |
| [Asynchronous](#asynchronous) | `python -m pip install "ezstorages[aiosqlite]"` | `AsyncSession` |

## Connection settings

Save as `sqlite_setup.py`. Both drivers need foreign keys on every connection and explicit `BEGIN` so host rollback includes accounting writes.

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

Call `configure_sqlite()` before the first connection.

## Synchronous

Start in the directory containing [`sqlite_setup.py`](#connection-settings). Create a fresh `books.db` and reuse `engine` for the [Python walkthrough](./walkthrough).

```python
import ezstorages
from sqlmodel import SQLModel, create_engine
from sqlite_setup import configure_sqlite

engine = create_engine("sqlite:///./books.db")
configure_sqlite(engine)
SQLModel.metadata.create_all(engine)
```

Importing `ezstorages` registers its tables with SQLModel.

Existing applications should use host migrations instead of `create_all()` and pass their session to `Accounting`. For temporary books, use `sqlite:///:memory:`.

## Asynchronous

Run this example beside [`sqlite_setup.py`](#connection-settings). It prints `0` because the temporary database has no postings.

```python
import asyncio
from ezstorages.asyncio import Accounting
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlite_setup import configure_sqlite

async def main() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    configure_sqlite(engine.sync_engine)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine) as session, session.begin():
            books = Accounting(session)
            print(await books.balance("bank"))
    finally:
        await engine.dispose()

asyncio.run(main())
```

For [async operations](./api#async-application) with persistent books, use `sqlite+aiosqlite:///./books.db`.

## Concurrent writes

SQLite allows one writer. Accounting writes reserve it before checking event IDs and periods. Reads do not reserve it but can delay commits.

If a read-to-write upgrade returns `SQLITE_BUSY`, roll back and retry the entire host transaction with the [same event IDs](./api#retry-the-same-event).
