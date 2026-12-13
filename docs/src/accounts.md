# Accounts

At the end of the year, the owner wants to know whether the shop made a profit. The bank balance alone cannot answer this question. A loan increases cash without earning income, and an unpaid bill can reduce profit before cash leaves the bank.

The **annual profit or loss account** summarizes the difference between the year’s income and expenses. A profit increases equity, a loss reduces it, and equal income and expenses mean the shop breaks even. We will use a single month to examine how the entries produce that result.

<Concept src="/accounts.webp" alt="At year-end the shopkeeper totals the ledger with sales receipts on one side and electricity and rent bills on the other.">
  The shopkeeper compares the year’s <strong>income</strong> with its <strong>expenses</strong>. The amounts recorded in the ledger determine profit or loss, not the number of receipts.
</Concept>

## Accounts in this class

### 9200 Annual profit or annual loss

At year-end, this account brings income and expenses together before the result is transferred to [equity](./liabilities-and-equity#retained-earnings). Income credits in excess of expense debits give a profit. If the debits are larger, the difference is a loss.

To see how the result is established, first check the postings, then compare profit with the changes in equity and cash. The January reports below calculate the result directly from the ledger. They do not post a year-end entry to 9200.

#### Trial balance

Before preparing the financial statements, check whether the postings balance. A **trial balance** lists each account’s debits, credits and net balance. Since every journal entry contains equal debits and credits, the two columns must also have equal totals across the whole ledger.

##### Compare the accounts

The owner deposited CHF 1,000 in December and the shop paid CHF 120 in January rent. Bank appears in both columns: the deposit increased cash with a debit and the rent payment reduced it with a credit. Subtracting the credit from the debit gives a CHF 880 debit balance.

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
balances = await accounting.trial_balance()
for row in balances:
    print(row.account.name, row.debit, row.credit, row.net)
```

##### Check the totals

Bank and Rent contribute CHF 1,000 and CHF 120 respectively to the debit column. Capital and Bank contribute the same amounts to the credit column. Each column totals CHF 1,120, so their difference is zero.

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

Equal totals establish that the arithmetic balances. They cannot reveal a missing transaction or a payment charged to the wrong account. For example, debiting Equipment instead of Rent would still balance, but it would overstate assets and profit. Compare the [general ledger](./assets#general-ledger) with the original bills to check the classification.

##### Print and save a trial balance

With the [console tools](./api#console-tables) installed, print the totals you just checked. Redirect the output to save a text copy.

<Flow :steps="[['Accounts', '3 balances', 'book'], ['Table', 'Terminal', 'balance'], ['Text copy', 'report.txt', 'file']]" />

```python
from contextlib import redirect_stdout
from ezstorage import console

console.trial_balance(balances)
with open("report.txt", "w", encoding="utf-8") as file:
    with redirect_stdout(file):
        console.trial_balance(balances)
```

#### Financial statements

Three reports answer different questions about the same transactions. The **income statement** measures performance over a period. The **balance sheet** shows assets, liabilities and equity at a particular date. The **cash flow statement** explains how cash changed over the period.

##### Record January’s activity

Keep the deposit and rent from the trial balance. Add a CHF 300 cash sale on January 5 and a CHF 200 equipment purchase on January 20. The equipment will serve the shop beyond January, so the purchase exchanges one asset, cash, for another. This simplified example omits VAT, inventory costs and depreciation.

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

##### Choose the dates

January’s profit depends on activity from January 1 through January 31. The closing bank balance, however, also depends on the cash the shop held before January. Use `period` for movements during the month and `through_end` for all entries up to and including January 31.

<Flow :steps="[['Dec 31', 'Opening', 'date'], ['January', 'Activity', 'date'], ['Jan 31', 'Closing', 'book']]" />

```python
from ezstorage import reports, schemas

period = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
through_end = schemas.ReportFilter(end=period.end)

entries = await accounting.journal(through_end)
closing_balances = await accounting.trial_balance(through_end)
movements = await accounting.trial_balance(period)
accounts = await accounting.chart()
```

##### General ledger

Bank opens with CHF 1,000. The sale adds CHF 300, rent removes CHF 120 and equipment removes CHF 200. The closing balance is CHF 980. The unpaid electricity bill appears in Power and Payable, but not in Bank.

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

##### Income statement

The sale earned CHF 300. January’s expenses include CHF 120 for rent and CHF 20 for electricity, even though the electricity bill remains unpaid. Net income is CHF 300 − CHF 120 − CHF 20 = CHF 160.

<Flow :steps="[['Sales', '300', 'bill'], ['Expenses', '140', 'wallet'], ['Profit', '160', 'book']]" operators="−=" />

```python
income = reports.income_statement(movements)
print(income.net_income)  # 160.00
```

If these were the only transactions for the entire year, closing income and expenses into 9200 would give a CHF 300 credit and CHF 140 in debits. The remaining CHF 160 credit would represent the profit to transfer to equity. Here the year is still open, so the report shows January’s profit without making that transfer.

##### Balance sheet

At month-end, CHF 980 in cash and CHF 200 in equipment give total assets of CHF 1,180. Subtracting the CHF 20 payable leaves equity of CHF 1,160. We can check this independently: the owner’s original CHF 1,000 contribution plus CHF 160 of profit gives the same figure.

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

`sheet.difference` subtracts liabilities and equity from assets. A zero difference confirms that the classified amounts balance. Also inspect `sheet.unclassified`: offsetting balances in accounts without a classification could otherwise go unnoticed.

##### Print the balance sheet

Use the [console tools](./api#console-tables) to show how liabilities and equity finance the CHF 1,180 in assets.

<Flow :steps="[['Assets', '1,180', 'bank'], ['Liabilities', '20', 'bill'], ['Equity', '1,160', 'wallet']]" operators="=+" />

```python
from ezstorage import console

console.statement(sheet)
```

##### Cash flow

How can the shop earn CHF 160 while its cash falls by CHF 20? Start with profit, add back the CHF 20 electricity expense that has not yet been paid, then subtract the CHF 200 spent on equipment. The result is CHF 160 + CHF 20 − CHF 200 = −CHF 20.

<Flow :steps="[['Operations', '180', 'cash'], ['Equipment', '200', 'bill'], ['Cash change', '−20', 'bank']]" operators="−=" />

```python
cash_flow = reports.cash_flow_statement(entries, accounts, period)
print(cash_flow.net_change)  # -20.00
print(cash_flow.closing)  # 980.00
```

EZstorages measures cash movements in accounts marked `cash`. It uses the other accounts in each entry to classify the activity. Supply complete entries without a cost-center filter so the report can examine both sides.

| Noncash account kind | Activity |
| --- | --- |
| income, expense | operating |
| asset | investing |
| liability, equity | financing |
| unclassified | unclassified |

Use `activities` to override a noncash account’s group. Mixed groups in one entry
leave its net cash change unclassified.

##### Bank reconciliation

**Bank reconciliation** compares the shop’s cash records with the bank’s independent statement. The aim is to explain each difference before deciding whether the shop needs to record a correction.

The sale and rent appear in both records. The bank has not yet listed the CHF 200 equipment payment, and the shop has not recorded a CHF 5 bank fee. Both records start at CHF 1,000.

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
statement = (
    reports.StatementLine(id="1", date=date(2026, 1, 5), amount="300"),
    reports.StatementLine(id="2", date=date(2026, 1, 10), amount="-120"),
    reports.StatementLine(id="3", date=date(2026, 1, 31), amount="-5"),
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

The bank statement closes at CHF 1,175, while the ledger closes at CHF 980. The reported difference is the ledger balance less the statement balance: CHF 980 − CHF 1,175 = −CHF 195. The pending payment explains −CHF 200 and the missing fee explains +CHF 5. Record the verified fee before closing; do not record the equipment payment twice.

The report matches signed amounts and dates. If a statement line supplies a reference, it must match the entry key. `date_tolerance=2` allows a difference of up to two days in either direction. Ambiguous matches remain unresolved for review. Running the report does not change the ledger.

##### Budgets versus actual

A **budget** states the amount planned for an account. The **variance** is the actual amount less the budget. For rent, CHF 120 − CHF 100 = CHF 20. The positive variance means the shop spent CHF 20 more than planned.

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

If no budget was supplied, the variance is `None`. A zero variance would mean the shop set a budget and met it exactly.

#### Closing periods

Once the shop has reviewed its [financial statements](#financial-statements), resolved discrepancies and posted any closing entries, it can protect the reported figures. **Closing a period** in EZstorages permanently prevents new postings dated within the selected range.

##### Lock January

For this exercise, continue with the original ledger. The bank statement above was a separate comparison example, so no fee has been posted. The January bank balance is still CHF 980.

<Flow :steps="[['Jan 1–31', 'Locked', 'lock'], ['Feb 1 onward', 'Open', 'date']]" />

```python
await accounting.close_period(date(2026, 1, 1), date(2026, 1, 31))
for closed in await accounting.closed_periods():
    print(closed.start, closed.end)  # 2026-01-01 2026-01-31
```

`close_period()` locks both dates and every day between them.

::: warning Not implemented yet
**Automatic year-end closing entries.** The balance sheet includes unclosed earnings, but locking a period does not post a transfer to retained earnings. Post any required closing journal before locking the dates.
:::

##### Corrections

Suppose the shop discovers in February that it recorded the CHF 120 rent payment in error. January is locked, so the shop records a reversal in February. The reversal credits Rent and debits Bank. A report through January 31 still shows CHF 980, while the balance including February rises to CHF 1,100.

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

<!--@include: ../examples/end.md-->
