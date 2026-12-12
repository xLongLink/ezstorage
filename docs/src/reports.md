# Reports

Reports require an existing, host-authorized ledger and an active transaction.
Both report methods return immutable tuples of typed Pydantic results.

Omit filters to read the entire ledger history:

```python
entries = await accounting.journal()
balances = await accounting.trial_balance()
```

## Date ranges

```python
from datetime import date
from ezstorage import schemas

filters = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
```

Both `start` and `end` are optional; `end` defaults to `date.max`.
Supplied bounds are inclusive and use the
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

Without a cost-center filter, every complete journal contributes equal debits
and credits, so the ledger's nets sum to zero:

$$
\text{Net}_a = \sum \text{Debits}_a - \sum \text{Credits}_a
\qquad\text{and}\qquad
\sum_a \text{Net}_a = 0
$$

For a CHF 1,000 capital deposit followed by CHF 120 rent:

| Account | Debit | Credit | Net |
| --- | ---: | ---: | ---: |
| 1000 Bank | 1000.00 | 120.00 | 880.00 |
| 3000 Capital | 0.00 | 1000.00 | -1000.00 |
| Rent expense | 120.00 | 0.00 | 120.00 |

The bank row shows gross receipts and payments, not just the remaining CHF 880.
Capital's negative net represents a credit balance, not a loss.

Results include every account in the ledger, including zero-movement accounts,
ordered by account code. With `start`, results describe movements within the
range, not an opening balance plus movements. There are no ledger-wide totals.
Amounts are stored in integer minor units rather than floating point.

For example, if capital was deposited in December and rent was paid in January,
a January-only bank row has net `-120.00`, not `880.00`. Omit `start` and set
`end` to January 31 to include the opening capital.

## One account

The default reports cover the whole ledger. Select the matching row:

```python
cash_balance = next(balance for balance in balances if balance.account.id == cash.id)
print(cash_balance.net)
```

The application owns display formatting and rounding.

For grouped balance sheets and income statements, see
[financial statements](./statements.md).
