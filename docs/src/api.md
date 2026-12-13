<SectionIntro>

# Python API

Open a ledger, record a deposit and read the bank balance from Python.

</SectionIntro>

Use `ezstorage.Accounting` with a synchronous SQLAlchemy `Session`, or `ezstorage.asyncio.Accounting` with an `AsyncSession`. Both use the same posting rules and reports. Your script or [host application](./integration) owns the transaction.

For the learning path, start with [books and accounts](./books). Its examples use the file created below.

Install the `ezstorages` package with Python 3.12 or later:

```sh
python -m pip install ezstorages
```

## Synchronous script

On 1 January 2026 a host receives a refundable EUR 75 deposit. The host knows the money must be repaid, so it records a liability rather than income. Cash increases by a debit of EUR 75 and the liability increases by a credit of EUR 75. The entry balances: `75.00 + (−75.00) = 0.00`.

<Flow :steps="[['Credit deposits', '−EUR 75', 'book'], ['Debit bank', '+EUR 75', 'bank']]" />

Save this example as `deposit.py` and run `python deposit.py` once in a directory without `books.db`. `initialize()` creates settings for one set of books. The chart starts empty. The two `create_account()` calls add the categories this host needs.

<CodeExample>

```python
from datetime import date
from ezstorage import Accounting, database, models
from sqlalchemy.orm import Session


engine = database.create_engine("sqlite:///./books.db")
try:
    models.Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        books.initialize(currency="EUR")
        bank = books.create_account(code="bank", kind="cash")
        deposits = books.create_account(code="deposits", kind="liability")
        books.transfer(
            debit=bank,
            credit=deposits,
            amount="75.00",
            date=date(2026, 1, 1),
            key="deposit:1",
            description="Refundable deposit",
        )
        balance = books.balance(bank)
    print("Bank balance:", balance, "EUR")
finally:
    engine.dispose()
```

<template #console>

```text
Bank balance: 75.00 EUR
```

</template>
</CodeExample>

`session.begin()` starts a **transaction**. A successful exit saves all changes together; an escaping exception discards them. Use `books` only while its session and transaction are active. The `actor` records who performed the operation. Your application authorizes access before opening the database.

## Reopen a ledger

Run this second script from the same directory. Reusing the same file opens the same books, so look up the account by code.

<CodeExample>

```python
from ezstorage import Accounting, database
from sqlalchemy.orm import Session


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        accounts = {account.code: account for account in books.chart()}
        balance = books.balance(accounts["bank"])
    print(balance)
finally:
    engine.dispose()
```

<template #console>

```text
75.00
```

</template>
</CodeExample>

The second session sees the committed deposit. In later processes, reuse the database URL without repeating initialization or account creation. A second `initialize()` raises `IntegrityError` and cannot replace the original settings.

## Async application

If the deposit must succeed or fail with other database changes, pass your application’s SQLAlchemy or SQLModel `AsyncSession` to `Accounting`. A **session** tracks database work within a transaction. The **engine** manages the database connections.

The [host integration guide](./integration#own-the-transaction) provides a complete runnable async example. `await` waits for each ledger operation to finish. `Accounting` leaves commits, rollbacks and session cleanup under host control.

## Ledger operations

Call these methods directly with a synchronous session or prefix each call with `await` in async code.

| Method | Purpose |
| --- | --- |
| `initialize(currency="EUR")` | Initialize once. A base currency is required for foreign postings. |
| `create_account(code=..., kind=...)` | Add a bookkeeping account to the existing ledger. Optionally supply a name or an `account_id` UUID. |
| `chart()` | Return all accounts in code order, including unused accounts. |
| `transfer(...)` | Record a positive amount between two distinct accounts, as in the [deposit example](#synchronous-script). |
| `post(journal)` | Record a `schemas.Journal` with two or more [postings](./postings). |
| `balance(account, filters)` | Return debits minus credits for one account. |
| `journal(filters)` | Read complete entries in date order. |
| `trial_balance(filters)` | Return each account’s total debits, credits and net movement. |
| `reverse(entry_id, date=..., key=..., description=...)` | Offset an entry once while preserving the original. |
| `close_period(start, end)` | Block new postings in an inclusive date range. |
| `closed_periods()` | List closed periods and the actors who closed them. |

The host chooses unique text codes. For reporting, set `kind` to `cash`, `asset`, `liability`, `equity`, `income` or `expense`. The default `unclassified` is reported separately. Codes do not determine kinds.

Use two-decimal currencies and supply strings, integers or `Decimal`. The engine rejects floats and fractional minor units. Each posting must be nonzero, and the signed amounts must sum to zero in the base currency. Foreign postings retain their currency and signed source amount alongside the base amount.

## Reports

`reports` provides income statements, balance sheets, general ledgers, cash flows, reconciliation and budget comparisons. It takes immutable account, entry and balance values rather than opening a database. See [balances and reports](./reports) for runnable examples and input requirements.

`schemas.ReportFilter(start=..., end=..., cost_center=...)` selects inclusive dates and an optional posting label. Use period activity for an income statement and inception-to-date balances for a balance sheet.

## Database setup

Use `database.create_engine()` for synchronous sessions and `database.create_async_engine()` for async sessions. The URL selects the database driver.

| Storage | Synchronous URL | Async URL |
| --- | --- | --- |
| Temporary SQLite database | `sqlite:///:memory:` | `sqlite+aiosqlite:///:memory:` |
| SQLite file in the current directory | `sqlite:///./books.db` | `sqlite+aiosqlite:///./books.db` |
| PostgreSQL server | `postgresql+psycopg://user:password@localhost/books` | `postgresql+asyncpg://user:password@localhost/books` |

For synchronous PostgreSQL access, install its driver with `python -m pip install "psycopg[binary]>=3,<4"`.

SQLite allows one writer at a time. The library’s engine enables foreign key checks. PostgreSQL locks the single settings row to serialize accounting operations, including period closes and retries.

Accounts and entries carry a `source_id` so reports can reject data from different books. EZstorages generates this value once at initialization. It does not grant access or select a ledger.

For a LongLink Solution, use the request session when its database belongs to the accounting entity. Separate databases require separate sessions; a transaction in one cannot also commit changes in the other.

For a new database, `models.Base.metadata.create_all(engine)` creates missing tables before the synchronous transaction. The async example uses `connection.run_sync(models.Base.metadata.create_all)` for the same purpose. Neither updates existing table definitions. For an application managed by Alembic, include `models.Base.metadata` in its migration configuration and let the application apply schema changes.

The earlier multi-ledger schema is incompatible. Keep the original database intact and migrate each set of books to a separate database before using this API.

## Errors and retries

Invalid accounting input or state raises Python’s `ValueError`. Invalid schema inputs raise Pydantic’s `ValidationError`. Database errors propagate to the caller.

If confirmation of a transfer is lost, retry in the same database with the same actor, key and contents. An identical retry returns the original entry, even after the period closes. Reusing the key with different contents raises `ValueError`. This protection applies to journal entries, not to initialization or account creation.

Cancellation during a query can invalidate the connection. Roll back the whole transaction and retry it in a new session. To correct a committed mistake, [reverse the entry](./history#reverse-without-erasing) rather than changing its history.

## Console tables

Reports return data without printing it. Use `from ezstorage import console` to render journals, trial balances and statements explicitly. See [report output](./reports#preserve-provenance). The console is included in the standard installation.
