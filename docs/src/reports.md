# Reports

Reports require an existing, host-authorized ledger and an active transaction.
Both report methods return immutable tuples of typed Pydantic results.

## Date ranges

```python
from datetime import date
from ezstorage import schemas

filters = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
```

`end` is required. `start` is optional. Both bounds are inclusive and use the
journal's accounting date, not its recorded timestamp. Omit `start` to include
all history through `end`. An inverted range is rejected.

## Journal

```python
entries = await accounting.journal(filters)
for entry in entries:
    print(entry.date, entry.key, entry.description)
    for posting in entry.postings:
        print(posting.account_id, posting.amount)
```

Returns whole entries ordered by accounting date, recorded timestamp, and entry
UUID. Each entry retains its original posting order.

## Trial balance

```python
balances = await accounting.trial_balance(filters)
for balance in balances:
    print(balance.account.code, balance.debit, balance.credit, balance.net)
```

Each `Balance` contains an account, gross debit, gross credit, and
`net = debit - credit`. Debit and credit are nonnegative; net is debit-positive.
All amounts are `Decimal` values.

Results include every account in the ledger, including zero-movement accounts,
ordered by account code. With `start`, results describe movements within the
range, not an opening balance plus movements. There are no ledger-wide totals.
PostgreSQL aggregates exact integer minor units before conversion to `Decimal`.

## One account

Reports cover the whole ledger. Select the matching row:

```python
cash_balance = next(balance for balance in balances if balance.account.id == cash.id)
print(cash_balance.net)
```

The application owns display formatting and rounding.
