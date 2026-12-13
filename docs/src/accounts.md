# Accounts

Can the shop earn a profit while its bank balance falls?

**Profit** means income exceeds expenses. A loss means expenses exceed income. Cash can move differently: borrowing brings in cash without income, and an unpaid bill reduces profit before payment.

<Concept src="/accounts.webp" alt="At year-end the shopkeeper totals the ledger with sales receipts on one side and electricity and rent bills on the other.">
  The shopkeeper compares the year’s <strong>income</strong> with its <strong>expenses</strong>. The amounts recorded in the ledger determine profit or loss, not the number of receipts.
</Concept>

## 9200 Annual profit or annual loss

At year-end, 9200 collects income credits and expense debits. Transfer the difference to [equity](./liabilities-and-equity#retained-earnings). The January reports below calculate profit without posting that transfer.

### Trial balance

A **trial balance** lists debits, credits and balances by account. Equal debits and credits in every entry must give equal totals across the ledger.

The December deposit debits Bank. January rent credits it. Read across each row to find the balance in CHF.

<svg class="lesson" viewBox="0 0 420 178" role="img" aria-label="Bank: 1,000 debit and 120 credit, leaving 880. Capital: 1,000 credit. Rent: 120 debit.">
  <rect class="debit-box" x="107" y="12" width="90" height="152" rx="8"/>
  <rect class="credit-box" x="207" y="12" width="90" height="152" rx="8"/>
  <text x="16" y="39">Account</text><text x="16" y="78">Bank</text><text x="16" y="114">Capital</text><text x="16" y="150">Rent</text>
  <g text-anchor="end">
    <text x="182" y="39">Debit</text><text x="182" y="78">1,000</text><text x="182" y="114">0</text><text x="182" y="150">120</text>
    <text x="282" y="39">Credit</text><text x="282" y="78">120</text><text x="282" y="114">1,000</text><text x="282" y="150">0</text>
    <text x="402" y="39">Balance</text><text x="402" y="78">880</text><text x="402" y="114">−1,000</text><text x="402" y="150">120</text>
  </g>
  <path class="trace" d="M16 52H404"/>
</svg>

<!--@include: ../examples/shop.md-->

```python
from ezstorage import schemas

balances: tuple[schemas.Balance, ...] = accounting.trial_balance()
for row in balances:
    print(row.account.name, row.debit, row.credit, row.net)
```

<Equation :terms="[['Debits', '1,120'], ['Credits', '1,120'], ['Difference', '0']]" operators="−=" />

```python
from decimal import Decimal

debits = sum((row.debit for row in balances), Decimal("0.00"))
credits = sum((row.credit for row in balances), Decimal("0.00"))
print(debits - credits)  # 0.00
```

Zero cannot rule out omissions or a wrong account. Debiting Equipment instead of Rent would overstate assets and profit.

The <strong id="general-ledger">general ledger</strong> groups postings by account, while the **journal** lists transactions by date. Bank opened January with CHF 1,000. Paying CHF 120 rent left CHF 880. With no income or other expenses, January’s loss was CHF 120.

<strong id="print-and-save-a-trial-balance">Print the journal or save the trial balance</strong> with the [console tools](./api#console-tables).

::: details Python: Print the journal with account names and save the trial balance

```python
from contextlib import redirect_stdout
from ezstorage import console

labels = {row.account.id: row.account.name or row.account.code for row in balances}
console.journal(accounting.journal(), account_labels=labels)
console.trial_balance(balances)
with open("report.txt", "w", encoding="utf-8") as file:
    with redirect_stdout(file):
        console.trial_balance(balances)
```
:::

### Financial statements

Keep the rent and deposit. Add a cash sale and an equipment purchase. Ignore VAT, inventory costs and depreciation.

The equipment lasts beyond January. Buying it exchanges cash for another asset, so the payment does not reduce January’s profit.

<svg class="lesson" viewBox="0 0 420 156" role="img" aria-label="Sales bring in 300. Rent costs 120 and equipment costs 200. Bank falls from 1,000 to 980.">
  <text x="14" y="32">Sales</text><text x="14" y="68">Rent</text><text x="14" y="104">Equipment</text>
  <rect x="110" y="18" width="222" height="16" rx="4" fill="var(--inflow)"/>
  <rect x="110" y="54" width="88.8" height="16" rx="4" fill="var(--spend)"/>
  <rect x="110" y="90" width="148" height="16" rx="4" fill="var(--spend)"/>
  <g text-anchor="end"><text x="404" y="32">+300</text><text x="404" y="68">−120</text><text x="404" y="104">−200</text></g>
  <text x="210" y="139" text-anchor="middle">Bank: CHF 1,000 → CHF 980</text>
</svg>

::: details Python: Record the sale and equipment purchase

```python
from datetime import date

sales = accounting.create_account(code="sales", name="Sales", kind="income")
equipment = accounting.create_account(code="equipment", name="Equipment", kind="asset")

for day, key, debit, credit, amount in (
    (5, "sale", bank, sales, "300"),
    (20, "equipment", equipment, bank, "200"),
):
    accounting.transfer(
        debit=debit,
        credit=credit,
        amount=amount,
        date=date(2026, 1, day),
        key=key,
        description=key.title(),
    )
```
:::

<!--@include: ../examples/bill.md-->

Use `period` for January activity. Both dates are inclusive. Omitting the start date in `through_end` includes December’s deposit in closing balances.

::: details Python: Select January activity and closing balances

```python
from datetime import date
from ezstorage import schemas

period = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
through_end = schemas.ReportFilter(end=period.end)

entries = accounting.journal(through_end)
closing_balances = accounting.trial_balance(through_end)
movements = accounting.trial_balance(period)
accounts = accounting.chart()
print(accounting.balance(bank, period))  # -20.00
print(accounting.balance(bank, through_end))  # 980.00
```
:::

Pass the full journal through January to `general_ledger()`. It uses earlier postings to calculate the opening balance, then updates it after each January posting. The unpaid bill affects Power and Payable only.

::: details Python: Check Bank in the general ledger

```python
from ezstorage import reports

account_rows = reports.general_ledger(entries, accounts, period)
cash = next(row for row in account_rows if row.account.id == bank.id)
print(cash.opening, cash.closing)  # 1000.00 980.00
for line in cash.lines:
    print(line.date, line.amount, line.balance)
```
:::

<strong id="income-statement">Income statement.</strong> What did the shop earn in January? Include both rent (CHF 120) and unpaid electricity (CHF 20).

<Equation :terms="[['Sales', '300'], ['Expenses', '140'], ['Profit', '160']]" operators="−=" />

```python
from ezstorage import reports

income = reports.income_statement(movements)
print(income.net_income)  # 160.00
```

If nothing else happened all year, 9200 would have a CHF 160 credit after closing income and expenses.

<strong id="balance-sheet">Balance sheet.</strong> What does the shop own and owe on January 31? Equity should equal the CHF 1,000 contribution plus CHF 160 profit.

<svg class="lesson" viewBox="0 0 420 176" role="img" aria-label="Cash 980 plus equipment 200 equals equity 1160 plus 20 owed for electricity.">
  <text x="20" y="29">Assets · 1,180</text>
  <rect x="20" y="41" width="315.6" height="18" rx="4" fill="var(--inflow)"/>
  <rect x="335.6" y="41" width="64.4" height="18" rx="4" fill="var(--spend)"/>
  <text x="20" y="80">Cash 980</text><text x="400" y="80" text-anchor="end">Equipment 200</text>
  <text x="20" y="112">Equity + liabilities · 1,180</text>
  <rect x="20" y="123" width="373.6" height="18" rx="4" fill="var(--credit)"/>
  <rect x="393.6" y="123" width="6.4" height="18" rx="3" fill="var(--spend)"/>
  <text x="20" y="163">Equity 1,160</text><text x="400" y="163" text-anchor="end">Bill 20</text>
</svg>

::: details Python: Verify the balance sheet

```python
from ezstorage import reports

sheet = reports.balance_sheet(closing_balances)
print(sheet.total_assets)  # 1180.00
print(sheet.total_liabilities)  # 20.00
print(sheet.total_equity)  # 1160.00
print(sheet.difference)  # 0.00
```
:::

`sheet.difference` should be zero. Check `sheet.unclassified` too: unclassified balances could cancel each other.

::: details Python: Print the balance sheet

```python
from ezstorage import console

console.statement(sheet)
```
:::

<strong id="cash-flow">Cash flow.</strong> Why did cash fall? Add the unpaid CHF 20 back to profit to get CHF 180 from operations. Then deduct the equipment payment.

<Equation :terms="[['Operations', '180'], ['Equipment', '200'], ['Cash change', '−20']]" operators="−=" />

```python
from ezstorage import reports

cash_flow = reports.cash_flow_statement(entries, accounts, period)
print(cash_flow.net_change)  # -20.00
print(cash_flow.closing)  # 980.00
```

Use complete entries without cost-center filters. EZstorages classifies changes in `cash` by the other accounts in each entry.

| Noncash account kind | Activity |
| --- | --- |
| income, expense | operating |
| asset | investing |
| liability, equity | financing |
| unclassified | unclassified |

Use `activities` to override a noncash account’s group. Mixed groups in one entry
leave its net cash change unclassified.

### Reconciliation and budgets {#bank-reconciliation}

**Reconciliation** compares the ledger with an independent bank statement. Both start at CHF 1,000.

The bank has yet to list the equipment payment. The shop has yet to record a bank fee.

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

::: details Python: Match bank transactions

```python
from datetime import date
from ezstorage import reports

statement = (
    reports.StatementLine(id="1", date=date(2026, 1, 5), amount="300"),
    reports.StatementLine(id="2", date=date(2026, 1, 10), amount="-120"),
    reports.StatementLine(id="3", date=date(2026, 1, 31), amount="-5"),
)
reconciliation = reports.bank_reconciliation(
    accounting.journal(period),
    bank,
    statement,
    opening_balance="1000",
    statement_opening="1000",
)
print(len(reconciliation.matches))  # 2
print(reconciliation.difference)  # -195.00
```
:::

<Equation :terms="[['Ledger', '980'], ['Statement', '1,175'], ['Difference', '−195']]" operators="−=" />

The pending payment explains −CHF 200 and the missing fee +CHF 5. Record the verified fee, not the equipment payment again.

The report matches signed amounts, dates (here within two days) and any supplied reference against the entry key. It leaves ambiguous matches for review and makes no postings.

<strong id="budgets-versus-actual">Budget variance</strong> measures actual spending less planned spending. A positive rent variance means the shop overspent.

<svg class="lesson" viewBox="0 0 420 116" role="img" aria-label="Rent was 120 against a budget of 100. The extra 20 is over budget.">
  <text x="16" y="28">Rent · 120</text><text x="404" y="28" text-anchor="end">20 over</text>
  <rect x="18" y="44" width="320" height="20" rx="4" fill="var(--inflow)"/>
  <rect x="338" y="44" width="64" height="20" rx="4" fill="var(--spend)"/>
  <path class="trace" d="M338 32V80"/>
  <text x="338" y="99" text-anchor="middle">Budget · 100</text>
</svg>

::: details Python: Compare rent with the budget

```python
from ezstorage import reports

rent_balance = next(row for row in movements if row.account.id == rent.id)
budget = reports.Budget(account_id=rent.id, amount="100")
comparison = reports.budget_vs_actual((rent_balance,), (budget,))
print(comparison[0].variance)  # 20.00
```
:::

Zero means spending matched the budget. `None` means there was no budget.

### Closing periods

After reviewing the [statements](#financial-statements) and posting corrections, lock the period to permanently prevent new entries within it.

The statement comparison was hypothetical. No fee was posted, so Bank still holds CHF 980.

<Flow :steps="[['Jan 1–31', 'Locked', 'lock'], ['Feb 1 onward', 'Open', 'date']]" />

```python
from datetime import date

accounting.close_period(date(2026, 1, 1), date(2026, 1, 31))
for closed in accounting.closed_periods():
    print(closed.start, closed.end)  # 2026-01-01 2026-01-31
```

`close_period()` includes both dates.

::: warning Not implemented yet
**Automatic year-end closing entries.** The balance sheet includes unclosed earnings, but locking a period does not post a transfer to retained earnings. Post any required closing journal before locking the dates.
:::

<strong id="corrections">Corrections.</strong> Suppose the rent payment was recorded by mistake. Reverse it in February: debit Bank and credit Rent. January’s closing balance stays fixed.

<Equation :terms="[['Jan 31', '980'], ['Reversal', '120'], ['Feb 1', '1,100']]" operators="+=" />

::: details Python: Reverse the rent in February

```python
from datetime import date
from ezstorage import schemas

accounting.reverse(
    payment.id,
    date=date(2026, 2, 1),
    key="undo:rent",
    description="Rent recorded by mistake",
)
through_january = schemas.ReportFilter(end=date(2026, 1, 31))
print(accounting.balance(bank, through_january))  # 980.00
print(accounting.balance(bank))  # 1100.00
```
:::
