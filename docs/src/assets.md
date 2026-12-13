<script setup>
import BalanceLab from '../.vitepress/theme/BalanceLab.vue'
</script>

# Assets

## Current assets

### Cash and cash equivalents

- Cash on hand
- [Cash at bank (incl. Postfinance)](#accounting-fundamentals)
- Credit cards / debit cards

### Current assets with a stock exchange price

- Securities (with stock exchange price)
- Accumulated valuation adjustments on securities

### Trade receivables / Accounts receivable

- [Trade receivables / Accounts receivable](./sales#post-a-tax-inclusive-invoice)
- Accumulated value adjustments on trade receivables

### Other current receivables

- Advances and loans
- Accumulated value adjustments on advances and loans
- Input Tax VAT on cost of materials, goods, services, energy
- Input Tax VAT on investments and other operating costs
- Withholding tax receivable
- Tax at source on wages and salaries receivable / Withholding tax on …
- Receivables from social security and pension funds
- Other current receivables
- Accumulated value adjustments on other current receivables

### Inventories and non-invoiced services

- Inventories
- Goods in consignment
- Finished goods
- Unfinished goods
- Non-invoiced services

### Accrued income and prepaid expenses

- Accrued income and prepaid expenses

### Accounting fundamentals

Accounting tracks what a business owns, owes, earns and spends.

The owner deposits **CHF 1,000**. How much is left after rent?

<BalanceLab />

```python
capital = 1000
rent = 120
print(capital - rent)  # 880
```

#### Cash and profit

The deposit comes from the owner, so it isn’t income. With no sales, rent leaves a loss.

<Flow :steps="[['Sales', '0', 'bill'], ['Rent', '120', 'building'], ['Profit', '−120', 'book']]" operators="−=" />

```python
sales = 0
print(sales - rent)  # -120
```

#### Record a deposit {#post-your-first-journal}

Start with the owner’s first deposit, before paying rent. Bank tracks the cash received. Capital tracks how much the owner contributed.

`database` opens SQLite and `models` defines the tables. `AsyncSession` groups the changes. `Accounting` uses that session, a unique ledger ID from `uuid4()` and the name of the person recording the deposit.

Save this example as `deposit.py` and run `python deposit.py` with Python 3.12 or later. `asyncio.run()` starts the program. Each `await` waits for a database operation to finish.

<Flow :steps="[['Owner’s capital', 'CHF 1,000', 'wallet'], ['Bank balance', 'CHF 1,000', 'bank']]" />

<<< @/../examples/deposit.py

```text
Bank balance: 1000.00 CHF
```

### General ledger

The journal lists transactions by date. The general ledger groups them by account and shows each running balance.

#### Date ranges

In the [example ledger](#open-a-temporary-ledger), the owner deposited CHF 1,000 in December. January’s only payment was CHF 120 rent. January activity is −120, but the bank still holds CHF 880.

<svg class="lesson" viewBox="0 0 420 196" role="img" aria-label="A December deposit of 1000 and January rent of 120 give January activity of minus 120 but a closing bank balance of 880.">
  <text x="20" y="30">Dec · deposit</text><text x="208" y="30">Jan · rent</text>
  <text x="20" y="57" class="plus">+1,000</text><text x="208" y="57" class="minus">−120</text>
  <path class="trace" d="M184 14V180"/>
  <rect class="credit-box" x="196" y="76" width="209" height="40" rx="6"/>
  <rect class="debit-box" x="15" y="134" width="390" height="40" rx="6"/>
  <text x="208" y="101">Jan only</text><text x="389" y="101" text-anchor="end">−120</text>
  <text x="29" y="159">Through Jan 31</text><text x="389" y="159" text-anchor="end">+880</text>
</svg>

```python
from ezstorages import schemas

filters = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
closing = schemas.ReportFilter(end=filters.end)

print(await accounting.balance(bank, filters))  # -120.00
print(await accounting.balance(bank, closing))  # 880.00
```

Both dates count. Omit `start` to include earlier entries.

#### Journal

Read the journal to see which came first: the owner’s deposit or the rent payment.

<Flow :steps="[['Dec 31', 'Deposit', 'wallet'], ['Jan 10', 'Rent', 'building']]" />

```python
entries = await accounting.journal()
for entry in entries:
    print(entry.date, entry.description)
```

#### Running balance

Follow Bank through January. Include December’s deposit so the report can calculate the opening balance.

<Flow :steps="[['Opening', '1,000', 'bank'], ['Jan 10 · Rent', '120', 'building'], ['Closing', '880', 'bank']]" operators="−=" />

```python
from ezstorages import reports

accounts = await accounting.chart()
ledgers = reports.general_ledger(entries, accounts, filters)
cash = next(row for row in ledgers if row.account.id == bank.id)
print(cash.opening)  # 1000.00
for line in cash.lines:
    print(line.date, line.amount, line.balance)  # 2026-01-10 -120.00 880.00
```

#### Print the journal

When reviewing rent, show account names instead of IDs. Install the optional tables with `pip install 'ezstorages[console]'`.

<Flow :steps="[['Account ID', '8b7a…', 'book'], ['Printed label', 'Bank', 'bank']]" />

```python
from ezstorages import console

labels = {account.id: account.name or account.code for account in accounts}
console.journal(entries, account_labels=labels)
```

## Non-current assets

### Financial assets

- Securities
- Accumulated value adjustment on securities
- Loans
- Mortgages
- Accumulated value adjustment on loans and mortgages

### Shareholdings

- Shareholdings
- Accumulated value adjustments on shareholdings

### Movable tangible fixed assets

- Machinery
- Accumulated depreciation and value adjustments on machinery
- [Equipment and facilities](#straight-line-depreciation)
- Accumulated depreciation and value adjustments on equipment and facilities
- Office equipment (incl. ICT)
- Accumulated depreciation and value adjustemnts on office equipment (incl. ICT)
- Vehicles
- Accumulated depreciation and value adjustments on vehicles
- Other movable tangible assets
- Accumulated depreciation and value adjustments on other movable tangible assets

### Immovable tangible fixed assets

- Land and buildings
- Accumulated depreciation and value adjustments on land and buildings

### Intangible assets

- Patents, know-how, licences, trademarks, rights, development costs
- Accumulated depreciation and value adjustments on patents, know-how, licences, trademarks, development costs
- Goodwill
- Accumulated depreciation and value adjustments on goodwill

### Non-paid up basic, shareholder or foundation capital

- Non-paid up basic, shareholder or foundation capital

### Straight-line depreciation

In the [example ledger](#open-a-temporary-ledger), the business buys a tool in March for CHF 110. It expects to sell it for CHF 10 after three months. Depreciation spreads the cost of using the tool across those months.

<Flow :steps="[['Cost', '110', 'bill'], ['Resale value', '10', 'cash'], ['To allocate', '100', 'book']]" operators="−=" />

```python
from ezstorages import calculations

tool = await accounting.create_account(code="tool", name="Tool", kind="asset")
await accounting.transfer(
    debit=tool,
    credit=bank,
    amount="110.00",
    date=date(2026, 3, 1),
    key="tool:42",
    description="Buy a tool",
)
charges = calculations.straight_line_depreciation("110.00", "10.00", 3)
print(*charges)  # 33.33 33.33 33.34
```

#### Post each charge

Each month, record an expense and credit accumulated depreciation. Subtracting this running total from cost gives the tool’s book value. The last month absorbs the extra cent.

<svg class="lesson" viewBox="0 0 420 202" role="img" aria-label="Book value falls from 110 to 76.67 in March, 43.34 in April and 10 in May.">
  <path d="M18 158H402M18 148H402" class="trace"/>
  <path fill="var(--inflow)" d="M20 48H84V148H20ZM125 81.33H189V148H125ZM230 114.66H294V148H230Z"/>
  <path fill="var(--credit)" d="M20 148H84V158H20ZM125 148H189V158H125ZM230 148H294V158H230ZM335 148H399V158H335Z"/>
  <path class="trace" d="M84 48H125V81M189 81H230V115M294 115H335V148"/>
  <g text-anchor="middle">
    <text x="52" y="37">110.00</text><text x="157" y="70">76.67</text>
    <text x="262" y="104">43.34</text><text x="367" y="137">10.00</text>
    <text x="52" y="184">Cost</text><text x="157" y="184">March</text>
    <text x="262" y="184">April</text><text x="367" y="184">May</text>
  </g>
</svg>

```python
expense = await accounting.create_account(
    code="depreciation", name="Depreciation", kind="expense"
)
accumulated = await accounting.create_account(
    code="accumulated-depreciation", name="Accumulated depreciation", kind="asset"
)

for month, charge in enumerate(charges, start=3):
    await accounting.transfer(
        debit=expense,
        credit=accumulated,
        amount=charge,
        date=date(2026, month, 1),
        key=f"tool:42:2026:{month}",
        description="Monthly depreciation",
    )
    cost = await accounting.balance(tool)
    print(cost + await accounting.balance(accumulated))  # 76.67, 43.34, 10.00
```

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

<!--@include: ../examples/rent.md-->

<!--@include: ../examples/end.md-->
