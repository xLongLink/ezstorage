# Balances and reports

Run this read-only script beside `books.db` and `sqlite_setup.py` after [balanced postings](./postings) and before [reversing the settlement](./history).

## Movement and closing balance

A **balance** is debits minus credits. A date-filtered balance measures movement within the selected period, not necessarily the amount remaining at its end.

For 2–3 January, Bank moves by `−10 − 60 = −70`. Its earlier EUR 75 receipt leaves a closing balance of `75 − 70 = 5`.

Cash balances for 2–3 January 2026 (EUR):

| Account | Opening | Movement | Closing |
| :------ | ------: | -------: | ------: |
| Bank    |   75.00 |   −70.00 |    5.00 |
| Reserve |    0.00 |   +10.00 |   10.00 |
| **Total** | **75.00** | **−60.00** | **15.00** |

Set `start` and `end` for movement over an inclusive date range. Set only `end` for the closing balance.

```python
from datetime import date
from ezstorages import Accounting
from sqlmodel import Session, create_engine
from sqlite_setup import configure_sqlite


def inspect(books: Accounting) -> None:
    start = date(2026, 1, 2)
    end = date(2026, 1, 3)
    print(books.balance("bank", start=start, end=end), books.balance("bank", end=end))

    for row in books.trial_balance(end=end):
        print(row.account, row.debit, row.credit, row.net)


engine = create_engine("sqlite:///./books.db")
configure_sqlite(engine)
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session)
        inspect(books)
finally:
    engine.dispose()
```

## Read the trial balance

The **trial balance** lists gross debits, gross credits and net movement for codes with postings in the selected dates. Deposits appears even though its net is zero: both the receipt and settlement are included. A code without postings in the period has no row, and `balance()` returns zero for it.

The first line shows Bank’s movement and closing balance in cents: `-7000 500`. The Bank row’s `net` matches the closing balance because `trial_balance(end=end)` includes the initial deposit. Use `books.journal(start=start, end=end)` to inspect only the entries behind the 2–3 January movement.

## Preserve provenance

When exporting entries or trial balances, include the host’s identifier for the books and their base currency. Two projects can both use the code `bank` while keeping separate balances in different currencies.
