# API

Use `ezstorage` for a [synchronous script](#synchronous-script) or `ezstorage.asyncio` for an [async application](#async-application). Both expose the same [ledger operations](#ledger-operations). For the accounting lessons, [open a temporary ledger](#open-a-temporary-ledger) in a notebook.

Install the `ezstorages` package with Python 3.12 or later:

```sh
python -m pip install ezstorages
```

## Synchronous script

Suppose the owner deposits CHF 1,000 into a new business bank account on 1 January 2026. The bank asset increases by a debit of CHF 1,000. The owner’s equity increases by an equal credit. EZstorages represents debits as positive and credits as negative, so the entry balances: `1000.00 + (−1000.00) = 0.00`.

<Flow :steps="[['Owner’s capital', 'CHF 1,000', 'wallet'], ['Bank balance', 'CHF 1,000', 'bank']]" />

Save this example as `deposit.py` and run `python deposit.py`. It creates a **ledger**, an independent set of accounts and entries, in a local SQLite file.

```python
from datetime import date
from decimal import Decimal
from uuid import uuid4
from ezstorage import Accounting, run


def deposit(books: Accounting) -> Decimal:
    books.create_ledger(currency="CHF")
    bank = books.create_account(code="bank", kind="cash")
    capital = books.create_account(code="capital", kind="equity")
    books.transfer(
        debit=bank,
        credit=capital,
        amount="1000.00",
        date=date(2026, 1, 1),
        key="deposit:1",
        description="Owner deposit",
    )
    return books.balance(bank)


url = "sqlite+aiosqlite:///./books.db"
ledger_id = uuid4()
balance = run(url, ledger_id, deposit, actor="owner", create_tables=True)
print("Bank balance:", balance, "CHF")
```

```text
Bank balance: 1000.00 CHF
```

`run` calls `deposit` inside a **transaction**. It saves all changes together when the function returns and discards them if an exception escapes. Use `books` only inside that function. The `actor` identifies the person or process responsible for the entry. Your application must check access before selecting a ledger.

## Reopen a ledger

Append this code to the script. A second call to `run` opens a new session against the same file. Reuse the ledger ID and look up existing accounts by code.

```python
def read_balance(books: Accounting) -> Decimal:
    accounts = {account.code: account for account in books.chart()}
    return books.balance(accounts["bank"])


print(run(url, ledger_id, read_balance, actor="owner"))
```

```text
1000.00
```

The second session can see the committed deposit. To reopen these books in a later process, save `ledger_id` in your application and restore it as a `UUID`. Running the first example again generates a new ID and creates a separate ledger.

## Async application

If the deposit must succeed or fail with other database changes, pass your application’s SQLAlchemy or SQLModel `AsyncSession` to `Accounting`. A **session** tracks database work within a transaction. The **engine** manages the database connections.

This standalone version uses an empty in-memory database. Run it separately from the synchronous example. `await` waits for each ledger operation to finish.

<<< @/../examples/deposit.py

```text
Bank balance: 1000.00 CHF
```

The `session.begin()` block commits on success and rolls back if an exception escapes. `Accounting` leaves the outer transaction and session under your control. Concurrent tasks can share an engine, but each needs its own session. Dispose of the engine when the application finishes using it.

To reuse the synchronous `deposit` function above, replace the ledger creation, account creation, transfer and balance lookup inside the session block with these lines. Keep the construction of `accounting` and use a new ledger ID.

```python
from ezstorage.asyncio import apply

balance = await apply(accounting, deposit)
print("Bank balance:", balance, "CHF")  # Bank balance: 1000.00 CHF
```

## Ledger operations

Call these methods directly in a synchronous function or prefix each call with `await` in async code. `accounting.ledger_id` identifies the selected ledger in either case.

| Method | Purpose |
| --- | --- |
| `create_ledger(currency="CHF")` | Create the selected ledger once and set its base currency. |
| `create_account(code=..., kind=...)` | Add an account and return it for use in postings. |
| `chart()` | Return all accounts in code order, including unused accounts. |
| `transfer(...)` | Record a positive amount between two distinct accounts, as in the [deposit example](#synchronous-script). |
| `post(journal)` | Record a `schemas.Journal` with two or more [postings](./assets#post-your-first-journal). |
| `balance(account, filters)` | Return debits minus credits for one account. |
| `journal(filters)` | Read complete entries in date order. |
| `trial_balance(filters)` | Return each account’s total debits, credits and net movement. |
| `reverse(entry_id, date=..., key=..., description=...)` | Offset an entry once while preserving the original. |
| `close_period(start, end)` | Block new postings in an inclusive date range. |
| `closed_periods()` | List closed periods and the actors who closed them. |

Use strings, integers or `Decimal` for amounts. Floats are rejected. Each posting must be nonzero, and the signed amounts must sum to zero in the ledger’s base currency.

The `filters` argument is optional. To measure January activity in the synchronous example, append the following code. Import shared data types from `ezstorage` in both APIs.

```python
from ezstorage import schemas

period = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
entries = run(url, ledger_id, lambda books: books.journal(period), actor="owner")
print(len(entries), entries[0].description)  # 1 Owner deposit
```

Both dates are inclusive. Starting on 2 January would exclude the deposit and return an empty tuple. A filtered balance measures activity during the period, so it excludes any earlier opening balance.

## Database setup

Use the same connection URL with `run` or `database.create_engine()` from `ezstorage.asyncio`.

| Storage | URL |
| --- | --- |
| Temporary SQLite database | `sqlite+aiosqlite:///:memory:` |
| SQLite file in the current directory | `sqlite+aiosqlite:///./books.db` |
| PostgreSQL server | `postgresql+asyncpg://user:password@localhost/books` |

SQLite allows one writer at a time. The library’s engine enables foreign key checks to enforce relationships between records. PostgreSQL allows different ledgers to accept writes concurrently while serializing writes to the same ledger.

For a new database, `create_tables=True` creates missing tables before the synchronous transaction. The async example uses `connection.run_sync(models.Base.metadata.create_all)` for the same purpose. Neither updates existing table definitions. For an application managed by Alembic, include `models.Base.metadata` in its migration configuration and let the application apply schema changes.

## Errors and retries

Import `exceptions` from `ezstorage`. Invalid accounting operations raise `exceptions.AccountingError`. Invalid schema inputs raise Pydantic’s `ValidationError`. Database errors propagate to the caller.

If confirmation of a transfer is lost, retry with the same ledger, actor, key and contents. An identical retry returns the original entry, even after the period closes. Reusing the key with different contents raises `exceptions.IdempotencyError`. This protection applies to journal entries, not to creating ledgers or accounts.

Cancellation during a query can invalidate the connection. Roll back the whole transaction and retry it in a new session. To correct a committed mistake, [reverse the entry](./accounts#corrections) rather than changing its history.

## Open a temporary ledger

Run this cell once at the start of each accounting chapter in a notebook that supports `await`. Each chapter assumes a fresh ledger in Swiss francs.

<Flow :steps="[['SQLite', 'In memory', 'store'], ['Session', 'Active', 'book'], ['Ledger', 'CHF', 'cash']]" />

```python
from datetime import date
from uuid import uuid4
from ezstorage import models
from ezstorage.asyncio import Accounting, database
from sqlalchemy.ext.asyncio import AsyncSession

engine = database.create_engine("sqlite+aiosqlite:///:memory:")
async with engine.begin() as connection:
    await connection.run_sync(models.Base.metadata.create_all)

session = AsyncSession(engine)
await session.begin()
ledger_id = uuid4()
accounting = Accounting(session, ledger_id, actor="owner")
await accounting.create_ledger(currency="CHF")
```

Return to [Assets](./assets#post-your-first-journal) or the chapter you are studying. Run the examples in order in the same notebook using `accounting` and `date` from this cell.

## Finish the example

After the last exercise, close the session to roll back the practice transaction. Disposing of the engine discards the in-memory database.

```python
await session.close()
await engine.dispose()
```

## Console tables

Reports return data without printing it. To [print the journal](./assets#print-the-journal) or [save a trial balance](./accounts#print-and-save-a-trial-balance), install the optional Rich dependency:

```sh
python -m pip install "ezstorages[console]"
```
