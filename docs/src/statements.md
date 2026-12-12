# Financial statements

`ezstorage.reports` contains pure functions over immutable `schemas.Entry`,
`schemas.Account`, and `schemas.Balance` tuples. They do not query, post, print,
or change a transaction. The host authorizes and selects one ledger before
fetching their inputs. Mixed ledgers and duplicate account or entry IDs are rejected.

Amounts use exact base-currency minor units, then return `Decimal`. Calculations
do not depend on decimal-context precision, and aggregate totals can exceed the
per-posting limit. Floats, nonfinite values, and fractional minor units are rejected
when used in calculations. Reports do not combine source currencies.

Accounts use `kind`: `cash`, `asset`, `liability`, `equity`, `income`, `expense`,
or `unclassified`. Optional account names are retained on result accounts.
Rows use account-code order; journal lines use accounting date, recorded
timestamp, entry UUID, then original posting order.

## Fetch the right inputs

Given an authorized `accounting` engine inside the host's transaction:

```python
from datetime import date
from ezstorage import reports, schemas

period = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
through_end = schemas.ReportFilter(end=period.end)

entries = await accounting.journal(through_end)
closing_balances = await accounting.trial_balance(through_end)
movements = await accounting.trial_balance(period)
accounts = tuple(row.account for row in closing_balances)
```

Use complete history through `end` for running balances and cash flow.
Use period movements for income statements and budgets.
Use inception-to-date balances for balance sheets. Date bounds are inclusive.
Passing only January's entries cannot recover December's opening balance.
The functions cannot detect incomplete history or an incorrectly selected period.

The examples below assume these journals and no others:

| Date | Journal key | Debit | Credit |
| --- | --- | --- | --- |
| 2025-12-31 | capital | cash 1,000 | equity 1,000 |
| 2026-01-05 | sale | cash 300 | income 300 |
| 2026-01-10 | rent | expense 120 | cash 120 |
| 2026-01-20 | equipment | asset 200 | cash 200 |

## General ledger

```python
ledgers = reports.general_ledger(entries, accounts, period)
cash = next(row for row in ledgers if row.account.kind == "cash")
print(cash.opening, cash.debit, cash.credit, cash.closing)
# 1000.00 300.00 320.00 980.00
print([line.balance for line in cash.lines])
# [Decimal('1300.00'), Decimal('1180.00'), Decimal('980.00')]
```

`general_ledger(...) -> tuple[AccountLedger, ...]` includes zero-movement accounts.
Each result contains its `account`, `opening`, `lines`, gross `debit` and `credit`,
and `closing`. Every line retains `entry_id`, zero-based `posting_index`, `date`,
`key`, `description`, signed `amount`, optional `cost_center`, and running `balance`.

```text
opening = sum(postings before start)
line.balance = opening + sum(period postings through this line)
closing = opening + debit - credit
```

Omitting `start` gives zero opening. `ReportFilter(cost_center="west", end=...)` selects
that exact posting cost center for both opening and movements.
`ReportFilter.cost_center=None` includes all centers, including unset centers.
The selected slice need not be a balanced journal.

## Income statement

```python
income = reports.income_statement(movements)
print(income.total_income, income.total_expenses, income.net_income)
# 300.00 120.00 180.00
```

`income_statement(balances) -> IncomeStatement` returns `income` and `expenses`
tuples of `AccountAmount(account, amount)`, their totals, and `net_income`.
Credit-positive income is `-balance.net`; debit-positive expenses are
`balance.net`. Refunds and contra balances retain their signs.

```text
net_income = total_income - total_expenses
```

Non-income/expense kinds do not affect profit. `unclassified` rows are returned
separately in debit-positive form, not silently treated as income or expense.
Select a period before closing journals if you want profit before closing entries.

## Balance sheet

```python
sheet = reports.balance_sheet(closing_balances)
print(sheet.total_assets, sheet.total_liabilities, sheet.total_equity)
# 1180.00 0.00 1180.00
print(sheet.earnings, sheet.difference)
# 180.00 0.00
```

`balance_sheet(balances) -> BalanceSheet` groups `cash` and `asset` as assets,
with debit-positive amounts. Liabilities and equity use credit-positive amounts.
It returns account rows, section totals, unclosed `earnings`, `difference`,
and debit-positive `unclassified` rows.

```text
earnings = -sum(net of income and expense accounts)
total_equity = sum(credit-positive equity rows) + earnings
difference = total_assets - total_liabilities - total_equity
```

Earnings are included in `total_equity`, not inserted as a synthetic account.
Already-closed income/expense accounts contribute zero, avoiding double counting.
Unclassified accounts are excluded from the equation, so a nonzero difference
can expose suspense balances or incomplete inputs. Zero difference alone does
not prove correct classification.

## Cash flow

```python
cash_flow = reports.cash_flow_statement(entries, accounts, period)
print(cash_flow.operating, cash_flow.investing, cash_flow.financing)
# 180.00 -200.00 0.00
print(cash_flow.opening, cash_flow.net_change, cash_flow.closing)
# 1000.00 -20.00 980.00
```

`cash_flow_statement(...) -> CashFlowStatement` counts only accounts with
`kind="cash"`. Positive amounts are cash inflows. Internal cash transfers and
entirely noncash journals contribute zero.
It rejects `ReportFilter.cost_center`: posting-level filtering could omit
cash counterparts or break attribution. Fetch complete, unfiltered journals.

Default counterpart classification:

| Noncash account kind | Activity |
| --- | --- |
| income, expense | operating |
| asset | investing |
| liability, equity | financing |
| unclassified | unclassified |

These coarse defaults are not a substitute for accounting policy. Receivables,
inventory, and trade payables often belong to operating activities. Override
individual noncash accounts explicitly:

```python
receivable = next(account for account in accounts if account.code == "1100")
cash_flow = reports.cash_flow_statement(entries, accounts, period, activities={receivable.id: "operating"})
```

`activities` maps known noncash account UUIDs to `"operating"`, `"investing"`,
`"financing"`, or `"unclassified"`. A journal is classified only when all its
nonzero noncash counterparts share one activity. Otherwise its entire net cash
movement is `unclassified`; the function never invents allocations between
cash and noncash portions of compound journals. Review these journals or post
separate economically meaningful transactions when a split is needed.

```text
journal_cash = sum(postings to cash accounts)
net_change = operating + investing + financing + unclassified
closing = opening + net_change
```

The `lines` tuple identifies every nonzero period journal cash movement with
its `entry_id`, `date`, `description`, `activity`, and `amount`.

## Bank reconciliation

Select one cash account and the book entries for the statement window.
Unlike general ledger reporting, pass only that window's entries and supply
its opening balances explicitly.

```python
cash_account = cash.account
period_entries = tuple(entry for entry in entries if period.start <= entry.date <= period.end)
statement = (
    reports.StatementLine(id="bank-1", date=date(2026, 1, 5), amount="300", reference="sale"),
    reports.StatementLine(id="bank-2", date=date(2026, 1, 10), amount="-120", reference="rent"),
    reports.StatementLine(id="bank-3", date=date(2026, 1, 31), amount="-5"),
)
reconciliation = reports.bank_reconciliation(period_entries, cash_account, statement, opening_balance="1000", statement_opening="1000")
print(len(reconciliation.matches))
# 2
print(reconciliation.book_closing, reconciliation.statement_closing, reconciliation.difference)
# 980.00 1175.00 -195.00
```

`bank_reconciliation(...) -> BankReconciliation` returns `matches`,
`unmatched_statement`, `unmatched_postings`, and the closing balance comparison.
Each match pairs a `StatementLine` with a `BookPosting`, retaining the original
posting index even when a journal has multiple lines to the same account.
Statement deposits are positive; withdrawals are negative.

A candidate requires the exact signed amount and date.
`date_tolerance=2` allows an inclusive two-calendar-day difference.
When supplied, `StatementLine.reference` must equal the journal `key`.
Statement IDs must be unique.

Only mutually unique one-to-one candidates match. Duplicate amounts with
ambiguous dates or references remain outstanding; input order never resolves
ambiguity. There is no fuzzy amount, partial, split, or many-to-one matching.
Even balanced closing totals do not prove that every line matched.
No match is saved or cleared in the engine.

```text
book_closing = opening_balance + sum(selected account postings)
statement_closing = statement_opening + sum(statement amounts)
difference = book_closing - statement_closing
```

Here the equipment payment of 200 remains an outstanding book posting, and
the bank fee of 5 remains an unmatched statement line.

## Budgets versus actual

```python
expense_account = next(row.account for row in movements if row.account.kind == "expense")
comparison = reports.budget_vs_actual(movements, (reports.Budget(account_id=expense_account.id, amount="100"),))
expense = next(row for row in comparison if row.account.id == expense_account.id)
print(expense.budget, expense.actual, expense.variance)
# 100.00 120.00 20.00
```

`budget_vs_actual(balances, budgets) -> tuple[BudgetActual, ...]` returns every
supplied account. Budgets and actuals use natural presentation signs:
credit-positive income, liability, and equity; debit-positive other kinds.

```text
variance = actual - budget
```

A positive expense variance means overspending; a positive income variance
means income above budget. Missing budgets produce `budget=None` and
`variance=None`, distinct from an explicit zero budget.
Duplicate budgets and budgets for unknown accounts are rejected.
The host selects matching dates and cost-center scopes before passing balances;
budgets have no implicit annualization, proration, or percentage calculation.

## Design references

The implementation is independent; no upstream code was copied.
[Beancount's summarization](https://github.com/beancount/beancount/blob/master/beancount/ops/summarize.py)
illustrates opening balances and income-to-equity treatment.
[ERPNext cash flow](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/report/cash_flow/cash_flow.py)
uses account classifications and reconciles opening and closing cash.
[ERPNext bank reconciliation](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/bank_reconciliation_tool/bank_reconciliation_tool.py)
uses amounts, references, and dates as matching evidence.
