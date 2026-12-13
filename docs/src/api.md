<SectionIntro>

# Python API

Use the same ledger operations with synchronous or asynchronous sessions.

</SectionIntro>

## Synchronous script

For a new database, follow [Record a first entry](./books#record-a-first-entry). The script creates the tables, initializes the ledger and adds Bank and Deposits.

## Reopen a ledger

Run this read-only script beside `books.db` after the first deposit. Bind `ezstorage.Accounting` to a SQLAlchemy `Session` and look up accounts by code. Calling `initialize()` again raises `IntegrityError`.

<CodeExample>

```python
from ezstorage import Accounting, database
from sqlalchemy.orm import Session


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        for account in books.chart():
            print(account.code, account.kind, books.balance(account))
finally:
    engine.dispose()
```

<template #console>

```text
bank cash 75.00
deposits liability -75.00
```

</template>
</CodeExample>

The negative sign marks a credit balance. You owe EUR 75.

## Async application

Bind `ezstorage.asyncio.Accounting` to a SQLAlchemy or SQLModel `AsyncSession` and `await` each method. See [host integration](./integration#own-the-transaction) for a runnable example.

## Ledger operations

Use `Accounting` inside the caller’s transaction. Both APIs accept [exact amounts](./amounts) and follow the same [posting rules](./postings).

| Method | Purpose |
| --- | --- |
| `initialize(currency="EUR")` | Set up the ledger once. Foreign postings require a base currency. |
| `create_account(code=..., kind=...)` | Add an [account](./books#start-with-an-empty-chart). Optional fields include `name` and `account_id` (UUID). The default kind is `unclassified`. |
| `chart()` | List all accounts in code order, including unused accounts. |
| `transfer(...)` | Transfer a positive amount between two distinct accounts. |
| `post(journal)` | Record a `schemas.Journal` with 2–10,000 postings. |
| `balance(account, filters)` | Return debits minus credits for one account. |
| `journal(filters)` | Read complete entries in date order. |
| `trial_balance(filters)` | Return each account’s debits, credits and net movement. |
| `reverse(entry_id, date=..., key=..., description=...)` | Offset an entry once while preserving the original. |
| `close_period(start, end)` | Block new postings in an inclusive date range. |
| `closed_periods()` | List closed periods and the actors who closed them. |

## Reports

Omit `filters` for all activity or pass `schemas.ReportFilter(start=..., end=..., cost_center=...)`. Both dates are inclusive. The [report examples](./reports) show when to omit `start` to include opening balances.

## Database setup

Use `database.create_engine()` for synchronous sessions and `database.create_async_engine()` for async sessions.

| Storage | Synchronous URL | Async URL |
| --- | --- | --- |
| Temporary SQLite database | `sqlite:///:memory:` | `sqlite+aiosqlite:///:memory:` |
| SQLite file | `sqlite:///./books.db` | `sqlite+aiosqlite:///./books.db` |
| PostgreSQL | `postgresql+psycopg://user:password@localhost/books` | `postgresql+asyncpg://user:password@localhost/books` |

SQLite allows one writer at a time. The engine helpers enable [foreign key checks](./integration#schema-and-connection-setup).

PostgreSQL locks the settings row to serialize accounting operations, including period closes and retries. For synchronous access, install the driver with `python -m pip install "psycopg[binary]>=3,<4"`.

For new tables, use `models.Base.metadata.create_all(engine)` or, with an async connection, `await connection.run_sync(models.Base.metadata.create_all)`. To upgrade existing tables, use [application migrations](./integration#schema-and-connection-setup).

The earlier multi-ledger schema is incompatible. Keep the original database intact and migrate each set of books to a separate database before using this API.

## Errors and retries

If confirmation is lost, [retry the original request](./history#retry-the-same-event). For validation failures, database errors or cancellation, see [transaction recovery](./history#errors-and-transaction-ownership).

## Inspect results

Use Python's `print()` to inspect a returned [report](./reports). For example, `print(reports.balance_sheet(balances))` displays the Pydantic model.
