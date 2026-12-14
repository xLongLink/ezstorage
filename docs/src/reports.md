# Balances and reports

Run this read-only script beside `books.db` after [balanced postings](./postings) and before [reversing the settlement](./history).

## Movement and closing balance

A **balance** is debits minus credits. A date-filtered balance measures movement within the selected period, not necessarily the amount remaining at its end.

For 2–3 January, Bank moves by `−10 − 60 = −70`. Its earlier EUR 75 receipt leaves a closing balance of `75 − 70 = 5`.

<AccountingPrinciple kind="reports" />

Set `start` and `end` for movement over an inclusive date range. Set only `end` for the closing balance.

```python
from datetime import date
from ezstorages import Accounting, database, reports, schemas
from sqlalchemy.orm import Session


def inspect(books: Accounting) -> None:
    accounts = books.chart()
    bank = next(account for account in accounts if account.code == "bank")
    period = schemas.ReportFilter(start=date(2026, 1, 2), end=date(2026, 1, 3))
    cutoff = schemas.ReportFilter(end=period.end)
    print(books.balance(bank, period), books.balance(bank, cutoff))

    balances = books.trial_balance(cutoff)
    for row in balances:
        print(row.account.code, row.debit, row.credit, row.net)

    income = reports.income_statement(books.trial_balance(period))
    sheet = reports.balance_sheet(balances)
    print("Income:", income.net_income)
    print(
        "Assets, liabilities, equity:",
        sheet.total_assets,
        sheet.total_liabilities,
        sheet.total_equity,
    )
    print("Difference:", sheet.difference)

    entries = books.journal(cutoff)
    ledger = reports.general_ledger(entries, accounts, period)
    bank_ledger = next(row for row in ledger if row.account.id == bank.id)
    print("Bank ledger:", bank_ledger.opening, bank_ledger.closing)


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        inspect(books)
finally:
    engine.dispose()
```

## Choose the right inputs

The **trial balance** lists each account’s gross debits, gross credits and net movement. Equal totals detect imbalance, not omissions or incorrect classification.

An **income statement** compares income and expenses during a period. A **balance sheet** compares assets with liabilities and equity at a date. Use inception-to-date balances for the latter: `assets − liabilities − equity = 0`. Unclosed earnings are included in equity.

The **general ledger** groups postings by account and calculates opening and running balances. Supply entries from inception through the cutoff, including those before the requested period, so opening balances can be calculated.

## Preserve provenance

Detached accounts and entries retain a `source_id`. Reports reject mixed books and inconsistent history. This value identifies the source; it neither selects a database nor grants access.

Reports return data without printing. In the example above, `print(sheet)` displays the complete balance sheet. Use `print(sheet.total_assets)` to inspect only the asset total.
