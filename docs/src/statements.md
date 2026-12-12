# Financial statements

**January profit: CHF 180. Cash change: −CHF 20.** Why?

<figure class="cash-bridge" aria-label="January cash movements in CHF">
  <div><span>Sales</span><i style="width:100%"></i><b>+300</b></div>
  <div><span>Rent</span><i style="width:40%"></i><b>−120</b></div>
  <div><span>Equipment</span><i style="width:66.67%"></i><b>−200</b></div>
  <figcaption>Opening cash CHF 1,000 → Closing cash CHF 980</figcaption>
</figure>

Equipment costs cash but remains an asset. Only rent reduces this month's profit.

::: details How report functions handle data and precision
`ezstorages.reports` calculates results from the records you supply. It does
not access the database. Mixed ledgers and duplicate account or entry IDs are rejected.

Amounts use exact base-currency minor units, then return `Decimal`. Calculations
do not depend on decimal-context precision, and aggregate totals can exceed the
per-posting limit. Floats, nonfinite values, and fractional minor units are rejected
when used in calculations. Reports do not combine source currencies.

Accounts use `kind`: `cash`, `asset`, `liability`, `equity`, `income`, `expense`,
or `unclassified`. Optional account names are retained on result accounts.
Rows use account-code order; journal lines use accounting date, recorded
timestamp, entry UUID, then original posting order.
:::

## Fetch the right inputs

Use [two date ranges](./reports#date-ranges) inside one ledger transaction.

::: details Load entries, balances and accounts in Python

```python
from datetime import date
from ezstorages import reports, schemas

period = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
through_end = schemas.ReportFilter(end=period.end)

entries = await accounting.journal(through_end)
closing_balances = await accounting.trial_balance(through_end)
movements = await accounting.trial_balance(period)
accounts = tuple(row.account for row in closing_balances)
```
:::

| Variable | Includes | Use for |
| --- | --- | --- |
| `entries` | All journals through Jan 31 | General ledger and cash flow |
| `closing_balances` | All balances through Jan 31 | Balance sheet |
| `movements` | Jan 1–31 only | Income statement and budget |

::: details The four entries behind these reports

| Date | Journal key | Debit | Credit |
| --- | --- | --- | --- |
| 2025-12-31 | capital | cash 1,000 | equity 1,000 |
| 2026-01-05 | sale | cash 300 | income 300 |
| 2026-01-10 | rent | expense 120 | cash 120 |
| 2026-01-20 | equipment | asset 200 | cash 200 |
:::

## General ledger

<svg class="lesson" viewBox="0 0 420 174" role="img" aria-label="Bank balance starts at 1000, rises to 1300 after sales, falls to 1180 after rent and closes at 980 after equipment.">
  <path d="M46 111L155 36 264 66 373 116V128H46Z" fill="var(--vp-c-brand-soft)"/>
  <path d="M46 111L155 36 264 66 373 116" stroke="var(--inflow)" stroke-width="3" fill="none"/>
  <g fill="var(--inflow)"><circle cx="46" cy="111" r="5"/><circle cx="155" cy="36" r="5"/><circle cx="264" cy="66" r="5"/><circle cx="373" cy="116" r="5"/></g>
  <g text-anchor="middle">
    <text x="46" y="96">1,000</text><text x="155" y="23">1,300</text><text x="264" y="51">1,180</text><text x="373" y="101">980</text>
    <text x="46" y="154">Opening</text><text x="155" y="154">Sale</text><text x="264" y="154">Rent</text><text x="373" y="154">Equipment</text>
  </g>
</svg>

```python
ledgers = reports.general_ledger(entries, accounts, period)
```

::: details Running balances and cost centers

```python
cash = next(row for row in ledgers if row.account.kind == "cash")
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
:::

## Income statement

**300 sales − 120 rent = 180 profit.**

```python
income = reports.income_statement(movements)
print(income.net_income)  # 180.00
```

::: details Signs, refunds and closing entries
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
:::

## Balance sheet

<svg class="lesson" viewBox="0 0 420 176" role="img" aria-label="Assets of 1180 comprise cash 980 plus equipment 200. With no debt, equity equals 1000 capital plus 180 profit.">
  <text x="20" y="29">Assets · 1,180</text><text x="400" y="29" text-anchor="end">No debt</text>
  <rect x="20" y="41" width="315.6" height="18" rx="4" fill="var(--inflow)"/>
  <rect x="335.6" y="41" width="64.4" height="18" rx="4" fill="var(--spend)"/>
  <text x="20" y="80">Cash 980</text><text x="400" y="80" text-anchor="end">Equipment 200</text>
  <text x="20" y="112">Equity · 1,180</text>
  <rect x="20" y="123" width="322" height="18" rx="4" fill="var(--credit)"/>
  <rect x="342" y="123" width="58" height="18" rx="4" fill="var(--inflow)"/>
  <text x="20" y="163">Capital 1,000</text><text x="400" y="163" text-anchor="end">Profit 180</text>
</svg>

```python
sheet = reports.balance_sheet(closing_balances)
print(sheet.total_assets)  # 1180.00
print(sheet.difference)  # 0.00
```

::: details Earnings and unclassified accounts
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
:::

## Cash flow

```python
cash_flow = reports.cash_flow_statement(entries, accounts, period)
print(cash_flow.net_change)  # -20.00
print(cash_flow.closing)  # 980.00
```

::: details How to classify cash flows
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
cash_flow = reports.cash_flow_statement(
    entries, accounts, period, activities={receivable.id: "operating"}
)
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
:::

## Bank reconciliation

Match one cash account to the same statement dates. Supply both opening balances.

<svg class="lesson" viewBox="0 0 420 202" role="img" aria-label="Sales and rent match. Equipment appears only in the books and the fee only on the statement.">
  <text x="20" y="28">Books</text><text x="400" y="28" text-anchor="end">Bank statement</text>
  <path d="M145 60H275M145 98H275" stroke="var(--inflow)" stroke-width="2"/>
  <g fill="var(--vp-c-bg-alt)" stroke="var(--inflow)" stroke-width="2">
    <circle cx="210" cy="60" r="12"/><circle cx="210" cy="98" r="12"/>
    <path d="M204 60l4 4 8-9M204 98l4 4 8-9" fill="none"/>
  </g>
  <text x="20" y="65">Sale +300</text><text x="400" y="65" text-anchor="end">+300 Sale</text>
  <text x="20" y="103">Rent −120</text><text x="400" y="103" text-anchor="end">−120 Rent</text>
  <path d="M155 137H185M235 137H265M155 175H185M235 175H265" class="trace"/>
  <text x="20" y="142">Equipment −200</text><text x="400" y="142" text-anchor="end">Missing</text>
  <text x="20" y="180">Missing</text><text x="400" y="180" text-anchor="end">−5 Fee</text>
</svg>

::: details Match bank lines in Python

```python
cash_account = next(account for account in accounts if account.kind == "cash")
period_entries = tuple(
    entry for entry in entries if period.start <= entry.date <= period.end
)
statement = (
    reports.StatementLine(
        id="bank-1", date=date(2026, 1, 5), amount="300", reference="sale"
    ),
    reports.StatementLine(
        id="bank-2", date=date(2026, 1, 10), amount="-120", reference="rent"
    ),
    reports.StatementLine(id="bank-3", date=date(2026, 1, 31), amount="-5"),
)
reconciliation = reports.bank_reconciliation(
    period_entries,
    cash_account,
    statement,
    opening_balance="1000",
    statement_opening="1000",
)
print(len(reconciliation.matches))
# 2
print(
    reconciliation.book_closing,
    reconciliation.statement_closing,
    reconciliation.difference,
)
# 980.00 1175.00 -195.00
```
:::

::: details Matching rules and ambiguous payments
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

:::

## Budgets versus actual

**120 actual − 100 budget = 20 over budget.**

::: details Compare rent with the budget in Python

```python
expense_account = next(
    row.account for row in movements if row.account.kind == "expense"
)
comparison = reports.budget_vs_actual(
    movements, (reports.Budget(account_id=expense_account.id, amount="100"),)
)
expense = next(row for row in comparison if row.account.id == expense_account.id)
print(expense.budget, expense.actual, expense.variance)
# 100.00 120.00 20.00
```
:::

::: details Variance signs and missing budgets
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
:::

## Design references

The implementation is independent; no upstream code was copied.
[Beancount's summarization](https://github.com/beancount/beancount/blob/master/beancount/ops/summarize.py)
illustrates opening balances and income-to-equity treatment.
[ERPNext cash flow](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/report/cash_flow/cash_flow.py)
uses account classifications and reconciles opening and closing cash.
[ERPNext bank reconciliation](https://github.com/frappe/erpnext/blob/develop/erpnext/accounts/doctype/bank_reconciliation_tool/bank_reconciliation_tool.py)
uses amounts, references, and dates as matching evidence.
