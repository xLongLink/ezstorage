# Python API

| Import | Usage |
| --- | --- |
| `from ezstorages import Ledger` | `Ledger(database_url="sqlite://")` accepts a synchronous [database URL](./databases). Each call runs in its own transaction. `close()` releases connections. |
| `from ezstorages.sync import Ledger` | `Ledger(session)` uses a SQLModel or SQLAlchemy `Session`. |
| `from ezstorages.asyncio import Ledger` | `Ledger(session)` uses an `AsyncSession`. Await each method. |

For both embedded APIs, start a transaction before calling any method, including reports. Use a separate session per request or concurrent task.

## Standalone accounts

`cash = ledger["cash"]` selects an account without registering it. `cash.debit(credit=...)` debits Cash. `cash.credit(debit=...)` credits Cash. Both take `amount`, `description` and optional `date` and `id` arguments. See the [Quickstart](./start#simple-usage).

`cash.balance()` and `cash.journal()` accept the same date range as [ledger reports](#reports). The journal includes all postings in each matching entry.

## Ledger operations

Pass arguments after `*` by keyword. Use `uuid.UUID` for IDs, `datetime.date` for dates and integer [minor units](./books#major-and-minor-units) for amounts.

| Method | Result |
| --- | --- |
| `transfer(*, debit, credit, amount, id, description, date=None)` | Posts a positive amount between distinct accounts. Defaults to today’s local date. Returns `models.Entry` with the debit first. |
| `post(*, id, date, description, postings)` | Returns `models.Entry` with the supplied postings in order. |
| `entry(entry_id)` | Returns the entry or `None`. |
| `reverse(entry_id, *, date, id, description)` | Returns an offsetting entry with `reversal_of` set to the original UUID. Supply a new UUID for `id`. |
| `close_period(start, end)` | Returns `models.ClosedPeriod`. An identical range returns the existing record. |
| `closed_periods()` | Tuple of closed periods in start date order. |

Standalone writes generate a new UUID when you omit `id`. For [retries](#retry-the-same-event), supply the original ID and date. Embedded writes require `id`.

Returned records are detached. Editing them does not update the database.

## Journal requirements

- Account codes: 1–255 characters. Codes are case-sensitive and need no registration.
- Description: 1–4,000 characters. The engine trims codes and descriptions before checking length.
- Postings: 2–10,000 ordered `(account, amount)` pairs. Each amount must be a nonzero integer with absolute value at most 9,000,000,000,000,000,000.

For the [EUR 75 settlement](./postings#split-a-credit), debit Deposits and credit Bank and Fees. The signed amounts must sum to zero.

```python
ledger.post(
    id=settlement_id,
    date=date(2026, 1, 3),
    description="Refund less fee",
    postings=[("deposits", 7_500), ("bank", -6_000), ("fees", -1_500)],
)
```

## Reports

All three methods accept `start` and `end` as inclusive keyword arguments. Omit both for all dates, including future entries. Omit `start` for a [closing balance](./reports).

| Method | Result |
| --- | --- |
| `balance(account, *, start=None, end=date.max)` | Debits minus credits, or zero if no postings match. |
| `trial_balance(*, start=None, end=date.max)` | Tuple of `schemas.Balance` rows ordered by account. Each has `account`, `debit`, `credit` and `net`. Includes active accounts with zero net movement. |
| `journal(*, account=None, start=None, end=date.max)` | Tuple of entries ordered by accounting date, recording time and UUID. Set `account` to select entries involving that account. |

## Retry the same event

Reuse the [business event UUID](./integration#retry-a-payment). An identical request returns the original entry, even after closing. Changing the date, description, ordered postings or reversal target raises `ValueError`.

## Errors

Invalid input raises `ValueError`, including Pydantic `ValidationError`. The engine also rejects:

- Calls outside a transaction or SQLite writes without [foreign keys and an outer transaction](./databases#sqlite).
- New entries in closed periods, inverted date ranges and overlapping period closures.
- Reversals of missing or already reversed entries, or reversals dated before the original.

Let errors leave `session.begin()` to roll back the transaction. After connection loss or cancellation, retry in a new session with the same event IDs.
