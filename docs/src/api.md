# Python API

## Reopen a ledger

Pass an active SQLModel or SQLAlchemy `Session` to `ezstorages.Accounting`. The [first entry](./books#record-a-first-entry) uses a host helper that does this for you. Immediately after recording the deposit, run this script beside `ledger.py` to read the liability in a new transaction.

```python
from ledger import open_books


with open_books() as books:
    print(books.balance("deposits"))
```

The script prints `-7500` (cents). The negative sign marks a credit balance. You owe EUR 75.

## Async application

Bind `ezstorages.asyncio.Accounting` to a SQLAlchemy or SQLModel `AsyncSession` and `await` each method. See the [SQLite setup](./sqlite#asynchronous) or the [PostgreSQL example](./postgresql#asynchronous).

## Ledger operations

Use `Accounting` inside the caller’s transaction. Both APIs accept [exact amounts](./amounts) and follow the same [posting rules](./postings).

Parameters after `*` are keyword-only. Use `datetime.date` values for accounting dates and `str` values for account codes, keys and descriptions.

| Method | Result |
| --- | --- |
| `transfer(*, debit, credit, amount, date, key, description)` | `models.Entry` with the debit first. Supply two distinct [account codes](./books#choose-account-codes) and a positive integer amount. |
| `post(journal)` | `models.Entry` with the ordered postings of a [`schemas.Journal`](#journal-requirements). |
| `reverse(entry_id, *, date, key, description)` | `models.Entry` with opposite amounts and `reversal_of` set to the original UUID. |
| `close_period(start, end)` | `models.ClosedPeriod` for the inclusive range. An identical range returns the existing record. |
| `closed_periods()` | Tuple of `models.ClosedPeriod` records in start date order. |
| `balance(account, *, start=None, end=date.max)` | Integer debits minus credits for one code, or zero when no postings match. |
| `journal(*, start=None, end=date.max)` | Tuple of `models.Entry` records ordered by accounting date, recording time and ID. |
| `trial_balance(*, start=None, end=date.max)` | Tuple of `schemas.Balance` rows in account code order. Each row computes `net` as `debit` minus `credit` for its `account`. |

When upgrading from the decimal API, convert all inputs to integer minor units, including retries. For example, `75` now means 75 cents, not EUR 75. Stored `units` already use minor units and must not be rescaled.

## Journal requirements

`models.Entry` and `models.ClosedPeriod` results are detached from the session. They remain readable after commit. Editing them in memory does not change stored records. Each `models.Posting` exposes `amount` in signed minor units, mapped to the `units` database column.

`schemas.Journal` requires a date, a [retry key](./history#retry-the-same-event) of 1–255 characters, a description of 1–4,000 characters and 2–10,000 `schemas.Posting` objects. Each posting requires an `account` and a nonzero integer `amount`. Schemas reject unknown fields. `post()` checks that the sum is exactly zero.

## Reports

Pass `start` and `end` as optional keyword arguments. Both dates are inclusive. Omit both for all activity. The [report example](./reports) shows when to omit `start` to include opening balances.

## Database setup

The host owns the engine and session. See [SQLite](./sqlite) or [PostgreSQL](./postgresql) for synchronous and asynchronous drivers, connection settings and transaction requirements.

## Errors and retries

Pydantic raises `ValidationError` for invalid schema fields. It is a subclass of `ValueError`. All operations require an active transaction. The following conditions raise `ValueError`:

| Operation | Rejection conditions |
| --- | --- |
| All writes | SQLite foreign keys are disabled or the outer database transaction is missing. |
| `post`, `transfer`, `reverse` | A key conflicts with another request or a new entry falls in a closed period. |
| `post` | The entry does not balance. |
| `transfer` | The amount is not positive or both codes identify the same account. |
| `reverse` | The original is missing, is dated later than the reversal or already has a different reversal. |
| `close_period` | The dates are inverted or overlap a different closed range. |
| `balance`, `journal`, `trial_balance` | The start date is later than the end date. |

If confirmation is lost, [retry the original request](./history#retry-the-same-event). For validation failures, database errors or cancellation, see [transaction recovery](./history#errors-and-transaction-ownership).
