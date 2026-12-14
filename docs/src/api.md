# Python API

## Reopen a ledger

After the [first deposit](./walkthrough#record-a-first-entry), open a new session on the same `engine` to check the liability:

```python
from ezstorages import Accounting
from sqlmodel import Session

with Session(engine) as session, session.begin():
    books = Accounting(session)
    print(books.balance("deposits"))
```

`-7500` cents is a credit: you owe EUR 75.

## Async application

Pass an `AsyncSession` to `ezstorages.asyncio.Accounting` and `await` each method.

## Ledger operations

`ezstorages.Accounting` takes a SQLModel or SQLAlchemy `Session`. Both APIs require an active host transaction.

After `*`, pass arguments by keyword. Use `datetime.date` for dates, `str` for codes, keys and descriptions, and `int` for amounts in [minor units](./amounts) (`7525` for EUR 75.25).

| Method | Result |
| --- | --- |
| `transfer(*, debit, credit, amount, date, key, description)` | Calls `post()` with the debit first and returns `models.Entry`. Supply two distinct [account codes](#account-codes) and a positive integer amount. |
| `post(journal)` | `models.Entry` with the ordered postings of a [`schemas.Journal`](#journal-requirements). |
| `reverse(entry_id, *, date, key, description)` | `models.Entry` with opposite amounts and `reversal_of` set to the original UUID. |
| `close_period(start, end)` | `models.ClosedPeriod` for the inclusive range. An identical range returns the existing record. |
| `closed_periods()` | Tuple of `models.ClosedPeriod` records in start date order. |
| `balance(account, *, start=None, end=date.max)` | Integer debits minus credits for one code, or zero when no postings match. |
| `journal(*, start=None, end=date.max)` | Tuple of `models.Entry` records ordered by accounting date, recording time and ID. |
| `trial_balance(*, start=None, end=date.max)` | Tuple of `schemas.Balance` rows in account code order. Each row computes `net` as `debit` minus `credit` for its `account`. |

**Decimal API migration:** Convert inputs and retries to minor units (`75` means 75 cents, not EUR 75). Never rescale stored `units`.

Returned records are detached: they remain readable after commit, and edits do not persist. `models.Posting.amount` maps to `units`.

## Account codes

The host validates its [chart of accounts](./books#choose-account-codes). EZstorages stores codes without registration, trims whitespace and requires 1–255 characters. Use stable codes: `Bank` and `bank` have separate balances.

## Journal requirements

| `schemas.Journal` field | Required value |
| --- | --- |
| `date` | Accounting date |
| [`key`](#retry-the-same-event) | 1–255 characters |
| `description` | 1–4,000 characters |
| `postings` | 2–10,000 `schemas.Posting` objects, each with `account` and nonzero integer `amount` |

Schemas reject unknown fields. `post()` requires a [zero total](./postings).

Each posting’s absolute amount must not exceed 9,000,000,000,000,000,000 minor units. Report totals may exceed this limit. Amounts reject `bool`, `str`, `float` and `Decimal`.

## Reports

Use `start` and `end` for inclusive period movement. Omit `start` for [closing balances](./reports) or both dates for all activity.

`trial_balance()` includes accounts with postings even when `net` is zero. For accounts without postings, it omits the row and `balance()` returns zero. Include the ledger identifier and base currency in exports.

## Database setup

The host authorizes access and selects one [SQLite](./sqlite) or [PostgreSQL](./postgresql) database per ledger before opening a session.

## Retry the same event

If confirmation is lost, repeat the original request. **Idempotency** means an identical retry returns the original entry even after closing. Keep the database-wide key, date, description, ordered postings and reversal target unchanged. The host handles duplicate business records separately.

For an incorrect entry, [reverse it](./walkthrough#close-january-and-reverse) instead. Each entry permits one direct reversal. A replacement can share that transaction but needs a new key.

## Errors and retries

Invalid fields raise Pydantic’s `ValidationError`, a `ValueError` subclass. Other `ValueError` conditions:

| Operation | Rejection conditions |
| --- | --- |
| All writes | SQLite foreign keys are disabled or the outer database transaction is missing. |
| `post`, `transfer`, `reverse` | A key conflicts with another request or a new entry falls in a closed period. |
| `post` | The entry does not balance. |
| `transfer` | The amount is not positive or both codes identify the same account. |
| `reverse` | The original is missing, is dated later than the reversal or already has a different reversal. |
| `close_period` | The dates are inverted or overlap a different closed range. |
| `balance`, `journal`, `trial_balance` | The start date is later than the end date. |

## Errors and transaction ownership

Each write uses a [savepoint](./architecture#transaction-lifecycle). Validation and database errors propagate. The host’s `session.begin()` commits on success and rolls back if an exception escapes.

Cancellation can invalidate the connection. Roll back fully and retry in a new session with the same keys.
