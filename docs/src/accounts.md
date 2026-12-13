# Accounts

- [Annual profit or annual loss](#income-statement)

## Trial balance

A trial balance lists every account. Across the whole ledger, total debits must equal total credits.

### Compare the accounts

The [example ledger](#open-a-temporary-ledger) records a CHF 1,000 deposit and CHF 120 rent. Bank appears on both sides because money came in and went out.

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

```python
balances = await accounting.trial_balance()
for row in balances:
    print(row.account.name, row.debit, row.credit, row.net)
```

### Check the totals

Add each column. The deposit and the rent each contribute to both totals.

<svg class="lesson" viewBox="0 0 420 146" role="img" aria-label="A level scale shows CHF 1,120 of debits balancing CHF 1,120 of credits.">
  <path d="M210 18V130M178 130H242M93 30H327M93 30L26 86H160ZM327 30L260 86H394Z" fill="none" stroke="currentColor" stroke-width="2"/>
  <circle cx="210" cy="30" r="6" fill="var(--vp-c-text-1)"/>
  <rect class="debit-box" x="24" y="86" width="138" height="40" rx="9"/>
  <rect class="credit-box" x="258" y="86" width="138" height="40" rx="9"/>
  <g text-anchor="middle">
    <text x="93" y="21">Debits</text><text x="327" y="21">Credits</text>
    <text class="plus" x="93" y="112">1,120</text><text class="minus" x="327" y="112">1,120</text>
  </g>
</svg>

```python
debits = sum(row.debit for row in balances)
credits = sum(row.credit for row in balances)
print(debits - credits)  # 0.00
```

Equal totals can’t tell you if rent went to the wrong account. Check the [general ledger](./assets#general-ledger) for that.

### Print and save a trial balance

With the [console tools](./assets#print-the-journal) installed, print the totals you just checked. Redirect the output to save a text copy.

<Flow :steps="[['Accounts', '3 balances', 'book'], ['Table', 'Terminal', 'balance'], ['Text copy', 'report.txt', 'file']]" />

```python
from contextlib import redirect_stdout
from ezstorages import console

console.trial_balance(balances)
with open("report.txt", "w", encoding="utf-8") as file:
    with redirect_stdout(file):
        console.trial_balance(balances)
```

## Financial statements

The income statement shows profit. The balance sheet shows what the business owns and owes. Cash flow explains the change in cash.

### Record January’s activity

Keep the deposit and rent from the trial balance. Add the sale on January 5 and the equipment purchase on January 20. The equipment costs cash but remains an asset.

<svg class="lesson" viewBox="0 0 420 156" role="img" aria-label="Sales bring in 300. Rent costs 120 and equipment costs 200. Bank falls from 1,000 to 980.">
  <text x="14" y="32">Sales</text><text x="14" y="68">Rent</text><text x="14" y="104">Equipment</text>
  <rect x="110" y="18" width="222" height="16" rx="4" fill="var(--inflow)"/>
  <rect x="110" y="54" width="88.8" height="16" rx="4" fill="var(--spend)"/>
  <rect x="110" y="90" width="148" height="16" rx="4" fill="var(--spend)"/>
  <g text-anchor="end"><text x="404" y="32">+300</text><text x="404" y="68">−120</text><text x="404" y="104">−200</text></g>
  <text x="210" y="139" text-anchor="middle">Bank: CHF 1,000 → CHF 980</text>
</svg>

```python
sales = await accounting.create_account(code="sales", name="Sales", kind="income")
equipment = await accounting.create_account(
    code="equipment", name="Equipment", kind="asset"
)

for day, key, debit, credit, amount in (
    (5, "sale", bank, sales, "300"),
    (20, "equipment", equipment, bank, "200"),
):
    await accounting.transfer(
        debit=debit,
        credit=credit,
        amount=amount,
        date=date(2026, 1, day),
        key=key,
        description=key.title(),
    )
```

<!--@include: ../examples/bill.md-->

### Choose the dates

Count only January’s sales and expenses for profit. Include December’s deposit to find the bank balance on January 31.

<Flow :steps="[['Dec 31', 'Opening', 'date'], ['January', 'Activity', 'date'], ['Jan 31', 'Closing', 'book']]" />

```python
from ezstorages import reports, schemas

period = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
through_end = schemas.ReportFilter(end=period.end)

entries = await accounting.journal(through_end)
closing_balances = await accounting.trial_balance(through_end)
movements = await accounting.trial_balance(period)
accounts = await accounting.chart()
```

### General ledger

Follow the bank account after each payment. The unpaid electricity bill never appears here because no cash moved.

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
cash = next(row for row in ledgers if row.account.id == bank.id)
print(cash.opening, cash.closing)  # 1000.00 980.00
```

### Income statement

Expenses include CHF 120 rent and CHF 20 for electricity.

<Flow :steps="[['Sales', '300', 'bill'], ['Expenses', '140', 'wallet'], ['Profit', '160', 'book']]" operators="−=" />

```python
income = reports.income_statement(movements)
print(income.net_income)  # 160.00
```

### Balance sheet

At month-end, the business owns CHF 980 in cash and CHF 200 in equipment. Subtract the CHF 20 bill to find the owner’s share.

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

```python
sheet = reports.balance_sheet(closing_balances)
print(sheet.total_assets)  # 1180.00
print(sheet.total_liabilities)  # 20.00
print(sheet.total_equity)  # 1160.00
print(sheet.difference)  # 0.00
```

**Assets = liabilities + equity.** Check `sheet.unclassified` even if the difference is zero.

### Print the balance sheet

Use the [console tools](./assets#print-the-journal) to show how liabilities and equity finance the CHF 1,180 in assets.

<Flow :steps="[['Assets', '1,180', 'bank'], ['Liabilities', '20', 'bill'], ['Equity', '1,160', 'wallet']]" operators="=+" />

```python
from ezstorages import console

console.statement(sheet)
```

### Cash flow

The unpaid bill reduces profit but hasn’t reduced cash yet.

<Flow :steps="[['Operations', '180', 'cash'], ['Equipment', '200', 'bill'], ['Cash change', '−20', 'bank']]" operators="−=" />

```python
cash_flow = reports.cash_flow_statement(entries, accounts, period)
print(cash_flow.net_change)  # -20.00
print(cash_flow.closing)  # 980.00
```

Only `cash` accounts count. Use complete entries without a cost-center filter.

| Noncash account kind | Activity |
| --- | --- |
| income, expense | operating |
| asset | investing |
| liability, equity | financing |
| unclassified | unclassified |

Use `activities` to override a noncash account’s group. Mixed groups in one entry
leave its net cash change unclassified.

### Bank reconciliation

Compare your books with the bank statement. The bank hasn’t listed the equipment payment yet, and your books are missing a CHF 5 fee.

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

```python
from ezstorages.reports import StatementLine

statement = (
    StatementLine(id="1", date=date(2026, 1, 5), amount="300"),
    StatementLine(id="2", date=date(2026, 1, 10), amount="-120"),
    StatementLine(id="3", date=date(2026, 1, 31), amount="-5"),
)
reconciliation = reports.bank_reconciliation(
    await accounting.journal(period),
    bank,
    statement,
    opening_balance="1000",
    statement_opening="1000",
)
print(len(reconciliation.matches))  # 2
print(reconciliation.difference)  # -195.00
```

Match by signed amount and date. A reference must match the entry key.
Ambiguous payments stay unmatched. `date_tolerance=2` allows two days either way.

### Budgets versus actual

You planned CHF 100 for rent but paid CHF 120. The difference is the amount over budget.

<svg class="lesson" viewBox="0 0 420 116" role="img" aria-label="Rent was 120 against a budget of 100. The extra 20 is over budget.">
  <text x="16" y="28">Rent · 120</text><text x="404" y="28" text-anchor="end">20 over</text>
  <rect x="18" y="44" width="320" height="20" rx="4" fill="var(--inflow)"/>
  <rect x="338" y="44" width="64" height="20" rx="4" fill="var(--spend)"/>
  <path class="trace" d="M338 32V80"/>
  <text x="338" y="99" text-anchor="middle">Budget · 100</text>
</svg>

```python
rent_balance = next(row for row in movements if row.account.id == rent.id)
budget = reports.Budget(account_id=rent.id, amount="100")
comparison = reports.budget_vs_actual((rent_balance,), (budget,))
print(comparison[0].variance)  # 20.00
```

**Variance = actual − budget.** No budget gives `None`.

## Closing periods

Closing locks a date range permanently. Review the [financial statements](#financial-statements) and post any closing entries first.

### Lock January

After the sale, rent and equipment purchase, the bank balance is CHF 980. Lock January so a late entry can’t change that report.

<Flow :steps="[['Jan 1–31', 'Locked', 'lock'], ['Feb 1 onward', 'Open', 'date']]" />

```python
await accounting.close_period(date(2026, 1, 1), date(2026, 1, 31))
for closed in await accounting.closed_periods():
    print(closed.start, closed.end)  # 2026-01-01 2026-01-31
```

`close_period()` locks both dates and every day between them. It does not transfer earnings to equity.

### Corrections

Suppose the rent payment was recorded by mistake. Reverse it in February. January’s closing balance stays at CHF 980.

<Flow :steps="[['Jan 31 · Bank', '980', 'lock'], ['Feb 1 · Reversal', '120', 'bill'], ['Bank', '1,100', 'bank']]" operators="+=" />

```python
await accounting.reverse(
    payment.id,
    date=date(2026, 2, 1),
    key="undo:rent",
    description="Rent recorded by mistake",
)
through_january = schemas.ReportFilter(end=date(2026, 1, 31))
print(await accounting.balance(bank, through_january))  # 980.00
print(await accounting.balance(bank))  # 1100.00
```

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

<!--@include: ../examples/rent.md-->

<!--@include: ../examples/end.md-->
