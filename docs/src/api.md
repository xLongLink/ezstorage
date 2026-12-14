# Python API

## Synchronous script

For a new database, follow [Record a first entry](./books#record-a-first-entry). The script creates the tables and records a deposit.

## Reopen a ledger

Run this read-only script beside `books.db` and `sqlite_setup.py` after the first deposit. Bind `ezstorages.Accounting` to a SQLAlchemy `Session` and look up balances by account code.

```python
from ezstorages import Accounting
from sqlmodel import Session, create_engine
from sqlite_setup import configure_sqlite


engine = create_engine("sqlite:///./books.db")
configure_sqlite(engine)
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session)
        print(books.balance("deposits"))
finally:
    engine.dispose()
```

The script prints `-7500` (cents). The negative sign marks a credit balance. You owe EUR 75.

## Async application

Bind `ezstorages.asyncio.Accounting` to a SQLAlchemy or SQLModel `AsyncSession` and `await` each method. See [host integration](./integration#own-the-transaction) for a runnable example.

## Ledger operations

Use `Accounting` inside the caller’s transaction. Both APIs accept [exact amounts](./amounts) and follow the same [posting rules](./postings).

| Method | Purpose |
| --- | --- |
| `transfer(...)` | Transfer a positive amount between two distinct [account codes](./books#choose-account-codes). |
| `post(journal)` | Record a `schemas.Journal` with 2–10,000 postings. |
| `balance(account, start=..., end=...)` | Return debits minus credits for one code, or zero if no postings match. |
| `journal(start=..., end=...)` | Read complete entries in date order. |
| `trial_balance(*, start=None, end=date.max)` | Tuple of `schemas.Balance` rows in account code order. Each row computes `net` as `debit` minus `credit` for its `account`. |
| `reverse(entry_id, date=..., key=..., description=...)` | Offset an entry once while preserving the original. |
| `close_period(start, end)` | Block new postings in an inclusive date range. |
| `closed_periods()` | List closed periods in order of start date. |

When upgrading from the decimal API, convert all inputs to integer minor units, including retries. For example, `75` now means 75 cents, not EUR 75. Stored `units` already use minor units and must not be rescaled.

## Journal requirements

`models.Entry` and `models.ClosedPeriod` results are detached from the session. They remain readable after commit. Editing them in memory does not change stored records. Each `models.Posting` exposes `amount` in signed minor units, mapped to the `units` database column.

`schemas.Journal` requires a date, a [retry key](./history#retry-the-same-event) of 1–255 characters, a description of 1–4,000 characters and 2–10,000 `schemas.Posting` objects. Each posting requires an `account` and a nonzero integer `amount`. Schemas reject unknown fields. `post()` checks that the sum is exactly zero.

## Reports

Pass `start` and `end` as optional keyword arguments. Both dates are inclusive. Omit both for all activity. The [report example](./reports) shows when to omit `start` to include opening balances.

## Database setup

The host creates and configures the engine. Use `sqlmodel.create_engine()` for synchronous sessions and `sqlalchemy.ext.asyncio.create_async_engine()` for async sessions.

| Storage | Synchronous URL | Async URL |
| --- | --- | --- |
| Temporary SQLite database | `sqlite:///:memory:` | `sqlite+aiosqlite:///:memory:` |
| SQLite file | `sqlite:///./books.db` | `sqlite+aiosqlite:///./books.db` |
| PostgreSQL | `postgresql+psycopg://user:password@localhost/books` | `postgresql+asyncpg://user:password@localhost/books` |

Synchronous SQLite uses Python's built-in driver. For async sessions, install the driver for your database:

```sh
pip install "ezstorages[aiosqlite]"  # SQLite
pip install "ezstorages[asyncpg]"    # PostgreSQL
```

Enable `PRAGMA foreign_keys=ON` on every SQLite connection before starting a transaction. Register the [SQLite connection settings](./books#record-a-first-entry) on `engine` for synchronous access or `engine.sync_engine` for async access.

SQLite allows one writer at a time. Reading balances does not reserve the writer. An accounting write reserves it before checking retry keys and closed periods. Keep read transactions short: they can delay a writer's commit.

If a transaction reads first and cannot upgrade to a writer because another session is writing, SQLite can return `SQLITE_BUSY`. Roll back the host transaction, then retry the whole operation with the same retry key.

Use PostgreSQL’s default `READ COMMITTED` isolation for writes. Writers lock `closed_periods` until the host transaction ends. This serializes postings, reversals and period closes while allowing reports to read committed entries. For synchronous access, install the driver with `pip install "psycopg[binary]>=3,<4"`.

For a fresh database, run `import ezstorages` and `from sqlmodel import SQLModel` before calling `SQLModel.metadata.create_all(engine)`. For an async connection, use `await connection.run_sync(SQLModel.metadata.create_all)`. See [schema setup](./integration#schema-and-connection-setup) for shared host databases.

## Errors and retries

If confirmation is lost, [retry the original request](./history#retry-the-same-event). For validation failures, database errors or cancellation, see [transaction recovery](./history#errors-and-transaction-ownership).
