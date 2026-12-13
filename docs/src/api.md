# Python API

Use `run()` for a standalone transaction. If a [host application](./integration) already manages the transaction, pass its session to the [async API](#async-application). Both use the same posting rules and reports.

Install the `ezstorages` package with Python 3.12 or later:

```sh
python -m pip install ezstorages
```

## Synchronous script

On 1 January 2026 a host receives a refundable EUR 75 deposit. The host knows the money must be repaid, so it records a liability rather than income. Cash increases by a debit of EUR 75 and the liability increases by a credit of EUR 75. The entry balances: `75.00 + (−75.00) = 0.00`.

<Flow :steps="[['Credit deposits', '−EUR 75', 'book'], ['Debit bank', '+EUR 75', 'bank']]" />

Save this example as `deposit.py` and run `python deposit.py` once in a directory without `books.db`. `initialize()` creates settings for one set of books. The chart starts empty. The two `create_account()` calls add the categories this host needs.

```python
from datetime import date
from decimal import Decimal
from ezstorage import Accounting, run


def deposit(books: Accounting) -> Decimal:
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
    return books.balance(bank)


url = "sqlite+aiosqlite:///./books.db"
balance = run(url, deposit, actor="user:42", create_tables=True)
print("Bank balance:", balance, "EUR")
```

```text
Bank balance: 75.00 EUR
```

`run` calls `deposit` inside a **transaction**. It saves all changes together when the function returns and discards them if an exception escapes. Use `books` only inside that function. The `actor` records who performed the operation. Your application authorizes access before opening the database.

## Reopen a ledger

Run this second script from the same directory. Each `run()` opens a transaction. Reusing the same file opens the same books, so look up the account by code.

```python
from decimal import Decimal
from ezstorage import Accounting, run


def read_balance(books: Accounting) -> Decimal:
    accounts = {account.code: account for account in books.chart()}
    return books.balance(accounts["bank"])


url = "sqlite+aiosqlite:///./books.db"
print(run(url, read_balance, actor="user:42"))
```

```text
75.00
```

The second session sees the committed deposit. In later processes, reuse the database URL and call `read_balance` without repeating `deposit`. A second `initialize()` raises `IntegrityError` and cannot replace the original settings.

## Async application

If the deposit must succeed or fail with other database changes, pass your application’s SQLAlchemy or SQLModel `AsyncSession` to `Accounting`. A **session** tracks database work within a transaction. The **engine** manages the database connections.

This standalone version uses an empty in-memory database. Run it separately from the synchronous example. `await` waits for each ledger operation to finish.

<<< @/../examples/deposit.py

```text
Bank balance: 75.00 EUR
```

The `session.begin()` block commits on success and rolls back if an exception escapes. `Accounting` leaves the outer transaction and session under your control. Concurrent tasks can share an engine, but each needs its own session. Dispose of the engine when the application finishes using it.

If you already have a blocking callback, `await ezstorage.asyncio.apply(accounting, callback)` runs it in the active transaction. Do not call `run()` to join an existing session.

## Ledger operations

Call these methods directly in a synchronous function or prefix each call with `await` in async code.

| Method | Purpose |
| --- | --- |
| `initialize(currency="EUR")` | Initialize once. A base currency is required for foreign postings. |
| `create_account(code=..., kind=...)` | Add a bookkeeping account to the existing ledger. Optionally supply a name or an `account_id` UUID. |
| `chart()` | Return all accounts in code order, including unused accounts. |
| `transfer(...)` | Record a positive amount between two distinct accounts, as in the [deposit example](#synchronous-script). |
| `post(journal)` | Record a `schemas.Journal` with two or more [postings](./integration#compound-entries). |
| `balance(account, filters)` | Return debits minus credits for one account. |
| `journal(filters)` | Read complete entries in date order. |
| `trial_balance(filters)` | Return each account’s total debits, credits and net movement. |
| `reverse(entry_id, date=..., key=..., description=...)` | Offset an entry once while preserving the original. |
| `close_period(start, end)` | Block new postings in an inclusive date range. |
| `closed_periods()` | List closed periods and the actors who closed them. |

The host chooses unique text codes. For reporting, set `kind` to `cash`, `asset`, `liability`, `equity`, `income` or `expense`. The default `unclassified` is reported separately. Codes do not determine kinds.

Use two-decimal currencies and supply strings, integers or `Decimal`. The engine rejects floats and fractional minor units. Each posting must be nonzero, and the signed amounts must sum to zero in the base currency. Foreign postings retain their currency and signed source amount alongside the base amount.

## Reports

Run this against the saved deposit. The January journal shows the receipt. The balance sheet shows EUR 75 of assets financed by EUR 75 of liabilities, leaving equity unchanged.

```python
from datetime import date
from ezstorage import reports, run, schemas

period = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
url = "sqlite+aiosqlite:///./books.db"
entries = run(url, lambda books: books.journal(period), actor="user:42")
cutoff = schemas.ReportFilter(end=period.end)
balances = run(url, lambda books: books.trial_balance(cutoff), actor="user:42")
sheet = reports.balance_sheet(balances)
print(len(entries), entries[0].description)  # 1 Refundable deposit
print(
    sheet.total_assets, sheet.total_liabilities, sheet.total_equity
)  # 75.00 75.00 0.00
```

Both dates are inclusive. A start date excludes earlier balances. Use a start and end for period activity, such as `reports.income_statement()`, and only an end date for a balance sheet. A cost center filter selects matching lines for balances but returns whole entries in the journal.

## Database setup

Use the same connection URL with `run` or `database.create_engine()` from `ezstorage.asyncio`.

| Storage | URL |
| --- | --- |
| Temporary SQLite database | `sqlite+aiosqlite:///:memory:` |
| SQLite file in the current directory | `sqlite+aiosqlite:///./books.db` |
| PostgreSQL server | `postgresql+asyncpg://user:password@localhost/books` |

SQLite allows one writer at a time. The library’s engine enables foreign key checks. PostgreSQL locks the single settings row to serialize accounting operations, including period closes and retries.

Accounts and entries carry a `source_id` so reports can reject data from different books. EZstorages generates this value once at initialization. It does not grant access or select a ledger.

For a LongLink Solution, use the request session when its database belongs to the accounting entity. Separate databases require separate sessions; a transaction in one cannot also commit changes in the other.

For a new database, `create_tables=True` creates missing tables before the synchronous transaction. The async example uses `connection.run_sync(models.Base.metadata.create_all)` for the same purpose. Neither updates existing table definitions. For an application managed by Alembic, include `models.Base.metadata` in its migration configuration and let the application apply schema changes.

The earlier multi-ledger schema is incompatible. Keep the original database intact and migrate each set of books to a separate database before using this API.

## Errors and retries

Import `exceptions` from `ezstorage`. Invalid accounting operations raise `exceptions.AccountingError`. Invalid schema inputs raise Pydantic’s `ValidationError`. Database errors propagate to the caller.

If confirmation of a transfer is lost, retry in the same database with the same actor, key and contents. An identical retry returns the original entry, even after the period closes. Reusing the key with different contents raises `exceptions.IdempotencyError`. This protection applies to journal entries, not to initialization or account creation.

Cancellation during a query can invalidate the connection. Roll back the whole transaction and retry it in a new session. To correct a committed mistake, [reverse the entry](./accounts#corrections) rather than changing its history.

## Console tables

Reports return data without printing it. Use `from ezstorage import console` to [print the journal or save a trial balance](./accounts#print-and-save-a-trial-balance). The console is included in the standard installation.
