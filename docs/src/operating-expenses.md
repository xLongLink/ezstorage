# Other operating expenses, depreciations and value adjustments, financial result

What does the shop owe for a month in the showroom if it sells nothing?

**Operating expenses** cover running the business. Unlike [chairs held for resale](./cost-of-materials), rent becomes an expense as the shop uses the space, regardless of sales.

<Concept src="/operating-expenses.webp" alt="Shop keys, a rental agreement and an electricity bill sit on the counter of a lit showroom full of unsold furniture.">
  Even if no chairs sell this month, the shop still incurs <strong>rent and electricity expenses</strong> for the showroom.
</Concept>

## Accounts in this class

- **6000 Rent and associated expenses** — Charge the showroom’s full January rent to January.

Paying CHF 120 increases Rent (debit) and decreases Bank (credit). The diagram shows which side increases each account type. Use the opposite side for decreases.

<svg class="lesson" viewBox="0 0 420 168" role="img" aria-label="Debits increase assets and expenses. Credits increase liabilities, equity and income.">
  <rect class="debit-box" x="12" y="12" width="192" height="144" rx="10"/>
  <rect class="credit-box" x="216" y="12" width="192" height="144" rx="10"/>
  <g text-anchor="middle">
    <text class="plus" x="108" y="43">Debit +</text>
    <text class="minus" x="312" y="43">Credit −</text>
    <path d="M28 57H188M232 57H392" class="trace"/>
    <text x="108" y="89">↑ Assets</text>
    <text x="108" y="119">↑ Expenses</text>
    <text x="312" y="83">↑ Liabilities</text>
    <text x="312" y="110">↑ Equity</text>
    <text x="312" y="137">↑ Income</text>
  </g>
</svg>

<!--@include: ../examples/start.md-->

```python
from ezstorage import money

rent_debit = money.decimal("120.00")
bank_credit = money.decimal("-120.00")
print(rent_debit + bank_credit)  # 0.00
```

The **chart of accounts** lists the shop’s accounts. [Bank](./assets#cash-and-cash-equivalents) already has the kind `cash`, so payments appear in the cash flow statement.

::: details Python: Add Rent to the chart

```python
from ezstorage import schemas

rent: schemas.Account = accounting.create_account(
    code="rent", name="Rent", kind="expense"
)
for account in accounting.chart():
    print(account.name)  # Bank, Capital, Rent
```
:::

The shop chose `rent` as its code. Each code must be unique within the books and contain 1–255 characters.

<strong id="cost-centers">Cost centers</strong> track costs within the same [set of books](./assets). Both wings of the shop share one Rent account. Tag this payment `east` to see the east wing’s share.

<Equation :terms="[['Account', 'Rent'], ['Cost center', 'east'], ['Amount', 'CHF 120']]" operators="→→" />

::: details Python: Post and filter the east wing’s rent

```python
from datetime import date
from ezstorage import schemas

accounting.transfer(
    debit=rent,
    credit=bank,
    amount="120.00",
    cost_center="east",
    date=date(2026, 1, 5),
    key="rent:jan:east",
    description="January rent",
)
east = schemas.ReportFilter(cost_center="east")
print(accounting.balance(rent, east))  # 120.00
```
:::

The filtered balance counts only `east` postings. `journal(east)` returns each matching entry in full.

- **6100 Maintenance and repair expenses, replacement of movable tangible assets** — A CHF 45 belt restores a saw. Assess a capacity upgrade separately as a possible asset.
- **6105 Leasing expense for movable tangible assets** — Distinguish saw rental from financing an asset through a [lease liability](./liabilities-and-equity#current-borrowing).
- **6200 Vehicle and transportation expenses** — Fuel: 10 litres × CHF 1.80 = CHF 18.
- **6260 Leasing expense and rental of vehicles** — Van hire of CHF 90 plus fuel brings the day’s transport cost to CHF 108.
- **6300 Insurance expense** — A CHF 360 quarterly premium costs CHF 120 per equal month. The rest stays [prepaid](./assets#prepayments).
- <strong id="energy-and-disposal">6400 Energy and disposal expenses</strong> — [Record January electricity](./liabilities-and-equity#record-an-unpaid-bill) in January even if paid in February.
- **6500 Administrative expense** — Postage for invoices, distinct from delivering furniture.
- **6570 IT and computing expenses, including leasing** — A subscription buys monthly access. A computer may be [equipment](./assets#straight-line-depreciation).
- **6600 Advertising expense** — A January newspaper advert costs CHF 80 in January, even if billed later.
- **6700 Other operational expense** — Ordinary costs without a more specific account, such as association dues.
- **6800 Depreciation and value adjustments on capital assets items** — The [tool’s](./assets#straight-line-depreciation) March charge is CHF 33.33 here. Account 1519 accumulates the credits.
- **6900 Financial expense** — Of a CHF 105 loan payment, CHF 100 reduces the debt. Only CHF 5 is interest expense.
- **6950 Financial income** — The shop earns CHF 8 on a deposit in the same month.

<Equation :terms="[['Earned', '8'], ['Incurred', '5'], ['Net interest', '3']]" operators="−=" />

```python
from ezstorage import money

interest_earned = money.decimal("8.00")
interest_incurred = money.decimal("5.00")
print(interest_earned - interest_incurred)  # 3.00
```

Use positive interest amounts in francs. Repaying principal does not affect profit.
