<SectionIntro>

# Balances and reports

Distinguish the change during a period from the amount remaining at the end.

</SectionIntro>

Run this page after [balanced postings](./postings). The books contain a EUR 75 receipt, a EUR 10 cash transfer, and a settlement paying out EUR 60 while earning EUR 15.

## Movement and closing balance

A **balance** is debits minus credits. A date-filtered balance measures movement within the selected period, not necessarily the amount remaining at its end.

For 2–3 January, Bank moves by `−10 − 60 = −70`. Its earlier EUR 75 receipt leaves a closing balance of `75 − 70 = 5`.

<Principle kind="reports" />

Run this read-only script from the directory containing `books.db`. Dates are inclusive. No setup or writes are needed.

<CodeExample>

```python
from datetime import date
from ezstorage import Accounting, database, reports, schemas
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

    deposits = next(account for account in accounts if account.code == "deposits")
    flow = reports.cash_flow_statement(
        entries,
        accounts,
        cutoff,
        activities={deposits.id: "operating"},
    )
    print("Cash:", flow.opening, flow.net_change, flow.closing)


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        inspect(books)
finally:
    engine.dispose()
```

<template #console>

```text
-70.00 5.00
bank 75.00 70.00 5.00
deposits 75.00 75.00 0.00
fees 0.00 15.00 -15.00
reserve 10.00 0.00 10.00
Income: 15.00
Assets, liabilities, equity: 15.00 0.00 15.00
Difference: 0.00
Bank ledger: 75.00 5.00
Cash: 0.00 15.00 15.00
```

</template>
</CodeExample>

## Choose the right inputs

The **trial balance** lists each account’s gross debits, gross credits and net movement. Equal totals detect imbalance, not omissions or incorrect classification.

An **income statement** compares income and expenses during a period. A **balance sheet** compares assets with liabilities and equity at a date. Use inception-to-date balances for the latter: `assets − liabilities − equity = 0`. Unclosed earnings are included in equity.

The **general ledger** groups postings by account and calculates opening and running balances. Supply entries from inception through the cutoff, including those before the requested period, so opening balances can be calculated.

A **cash flow statement** explains changes across all `cash` accounts. Here Bank holds EUR 5 and Reserve EUR 10, totaling EUR 15. The transfer between them does not change total cash.

By default, income and expense counterparts are operating, assets investing, and liabilities and equity financing. Mixed groups are unclassified. The example explicitly classifies the deposit liability as operating, because that is the host’s interpretation of this event. Review `unclassified` amounts rather than assuming every entry has been classified.

## Reconcile independent records

**Reconciliation** compares the books with a separate statement. Suppose a bank statement lists the receipt and reserve transfer but not the EUR 60 refund yet. Its balance is EUR 65; the books show EUR 5. Their difference is `5 − 65 = −60`.

<CodeExample>

```python
from datetime import date
from ezstorage import Accounting, database, reports
from sqlalchemy.orm import Session


def reconcile(books: Accounting) -> None:
    bank = next(account for account in books.chart() if account.code == "bank")
    statement = (
        reports.StatementLine(id="receipt", date=date(2026, 1, 1), amount="75.00"),
        reports.StatementLine(id="reserve", date=date(2026, 1, 2), amount="-10.00"),
    )
    result = reports.bank_reconciliation(books.journal(), bank, statement)
    print(len(result.matches), result.difference)


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        reconcile(books)
finally:
    engine.dispose()
```

<template #console>

```text
2 -60.00
```

</template>
</CodeExample>

Matching uses signed amounts, dates and any supplied references. Ambiguous matches remain unmatched. This report does not create entries; investigate differences before recording corrections.

## Preserve provenance

Detached accounts and entries retain a `source_id`. Reports reject mixed books and inconsistent history. This value identifies the source; it neither selects a database nor grants access.

Reports return data without printing. Use `from ezstorage import console` with `console.journal(entries)`, `console.trial_balance(balances)` or `console.statement(sheet)` when terminal rendering is wanted. Plain `print()` and host-owned exports need no console calls.

`reports.budget_vs_actual()` compares supplied budgets with account activity. The host provides the budgets and reporting period; the engine does not plan spending.

Next, protect and correct these records with [history controls](./history).
