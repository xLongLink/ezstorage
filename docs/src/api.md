# Python API

## Synchronous script

For a new database, follow [Record a first entry](./books#record-a-first-entry). The script creates the tables, initializes the ledger and adds Bank and Deposits.

## Reopen a ledger

Run this read-only script beside `books.db` after the first deposit. Bind `ezstorages.Accounting` to a SQLAlchemy `Session` and look up accounts by code. Calling `initialize()` again raises `IntegrityError`.

```python
from ezstorages import Accounting, database
from sqlalchemy.orm import Session


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        for account in books.chart():
            print(account.code, books.balance(account))
finally:
    engine.dispose()
```

The negative sign marks a credit balance. You owe EUR 75.

## Async application

Bind `ezstorages.asyncio.Accounting` to a SQLAlchemy or SQLModel `AsyncSession` and `await` each method. See [host integration](./integration#own-the-transaction) for a runnable example.

## Ledger operations

Use `Accounting` inside the caller’s transaction. Both APIs accept [exact amounts](./amounts) and follow the same [posting rules](./postings).

| Method | Purpose |
| --- | --- |
| `initialize(currency="EUR")` | Set up the ledger once. Foreign postings require a base currency. |
| `create_account(code=...)` | Add an [account](./books#start-with-an-empty-chart). Optional fields are `name` and `account_id` (UUID). |
| `chart()` | List all accounts in code order, including unused accounts. |
| `transfer(...)` | Transfer a positive amount between two distinct accounts. |
| `post(journal)` | Record a `schemas.Journal` with 2–10,000 postings. |
| `balance(account, start=..., end=...)` | Return debits minus credits for one account. |
| `journal(start=..., end=...)` | Read complete entries in date order. |
| `trial_balance(start=..., end=...)` | Return each account’s debits, credits and net movement. |
| `reverse(entry_id, date=..., key=..., description=...)` | Offset an entry once while preserving the original. |
| `close_period(start, end)` | Block new postings in an inclusive date range. |
| `closed_periods()` | List closed periods and the actors who closed them. |

## Reports

Pass `start` and `end` as optional keyword arguments. Both dates are inclusive. Omit both for all activity. The [report example](./reports) shows when to omit `start` to include opening balances.

## Database setup

Use `database.create_engine()` for synchronous sessions and `database.create_async_engine()` for async sessions.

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

SQLite allows one writer at a time. The engine helpers enable [foreign key checks](./integration#schema-and-connection-setup) and start deferred transactions. Reading balances does not reserve the writer. An accounting write reserves it before checking retry keys and closed periods. Keep read transactions short: they can delay a writer's commit.

If a transaction reads first and cannot upgrade to a writer because another session is writing, SQLite can return `SQLITE_BUSY`. Roll back the host transaction, then retry the whole operation with the same retry key.

PostgreSQL locks the settings row to serialize accounting operations, including period closes and retries. For synchronous access, install the driver with `pip install "psycopg[binary]>=3,<4"`.

For new tables, use `models.Base.metadata.create_all(engine)` or, with an async connection, `await connection.run_sync(models.Base.metadata.create_all)`. To upgrade existing tables, use [application migrations](./integration#schema-and-connection-setup).

The earlier multi-ledger schema is incompatible. Keep the original database intact and migrate each set of books to a separate database before using this API.

For existing single-ledger databases, keep `bh_accounts.kind` and `bh_lines.cost_center`. Their historical values remain in the database. The accounting API no longer reads these labels or accepts them as inputs. Balances include all postings in the selected dates, and reversals do not copy legacy labels.

## Errors and retries

If confirmation is lost, [retry the original request](./history#retry-the-same-event). For validation failures, database errors or cancellation, see [transaction recovery](./history#errors-and-transaction-ownership).
