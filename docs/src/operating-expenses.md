# Other operating expenses, depreciations and value adjustments, financial result

The shop needs a showroom before it can sell a chair. How much of the rent should it record if it sells nothing this month?

**Operating expenses** are costs of running the business. Unlike the [purchase cost of a chair held for resale](./cost-of-materials), showroom rent pays for the use of space over time. The shop records a full month’s rent when it has used the space for that month, regardless of sales.

<Concept src="/operating-expenses.webp" alt="Shop keys, a rental agreement and an electricity bill sit on the counter of a lit showroom full of unsold furniture.">
  Even if no chairs sell this month, the shop still incurs <strong>rent and electricity expenses</strong> for the showroom.
</Concept>

## Accounts in this class

### 6000 Rent and associated expenses

#### Debits and credits

To decide which account to debit, first identify what changed. The shop used CHF 120 worth of space and paid the landlord from Bank. The expense increased while a cash asset decreased.

Debits increase expense and asset accounts. Credits decrease them. The shop therefore debits Rent (+120) and credits Bank (−120). The diagram shows which side **increases** each type of account. To record a decrease, use the opposite side.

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

```python
rent_debit = 120
bank_credit = -120
print(rent_debit + bank_credit)  # 0
```

#### Chart of accounts

A **chart of accounts** is the list of accounts available for recording transactions. The shop uses the short names Bank and Rent for [Cash at bank (incl. Postfinance)](./assets#cash-and-cash-equivalents) and **Rent and associated expenses**.

Give each account a unique text code. Use `cash` for the bank so payments appear in the cash flow statement.

<Flow :steps="[['Cash', 'Bank', 'bank'], ['Expense', 'Rent', 'bill']]" operators="+" />

<!--@include: ../examples/start.md-->

```python
from ezstorage import schemas

bank = await accounting.create_account(code="bank", name="Bank", kind="cash")
rent_config = schemas.AccountConfig(code="rent", name="Rent", kind="expense")
rent = await accounting.create_account(rent_config)
for account in await accounting.chart():
    print(account.name)  # Bank, then Rent
```

`create_account()` accepts fields directly or an `AccountConfig` you can reuse across ledgers. Both forms return an `Account` linked to this ledger. Use a unique code of 1–255 characters.

#### Cost centers

The Rent account tells us what the shop paid for. To find out which part of the business used the space, add a **cost center**, a label that groups postings by department, location or project.

In this example each building has a separate ledger. Within a building, the east and west wings share the same Rent account. Tag the CHF 120 payment with `east` so the shop can report the east wing’s rent without creating another account.

<svg class="lesson" viewBox="0 0 420 200" role="img" aria-label="Buildings A and B have separate ledgers. Each ledger has its own east and west wing cost centers.">
  <g text-anchor="middle">
    <g id="building">
      <path d="M76 75V21H119V75M119 40H138V75M60 75H152" fill="none" stroke="currentColor" stroke-width="2"/>
      <path d="M84 32H92M102 32H110M84 44H92M102 44H110M84 56H92M102 56H110M125 51H132M125 62H132" stroke="currentColor" stroke-width="5"/>
      <path fill="none" stroke="currentColor" stroke-dasharray="4 4" d="M106 117V138H60V151M106 138H152V151"/>
      <text x="60" y="177">East</text><text x="152" y="177">West</text>
    </g>
    <use href="#building" x="208"/>
    <path class="trace" d="M210 16V184"/>
    <rect class="debit-box" x="20" y="82" width="172" height="35" rx="7"/>
    <rect class="credit-box" x="228" y="82" width="172" height="35" rx="7"/>
    <text x="106" y="105">Ledger A</text><text x="314" y="105">Ledger B</text>
  </g>
</svg>

```python
await accounting.transfer(
    debit=rent,
    credit=bank,
    amount="120.00",
    cost_center="east",
    date=date(2026, 1, 5),
    key="rent:jan:east",
    description="January rent",
)
east = schemas.ReportFilter(cost_center="east")
print(await accounting.balance(rent, east))  # 120.00
```

The filtered balance includes only postings tagged `east`. By contrast, `journal(east)` returns each matching entry in full, so you can inspect both sides even when other postings in the entry have different tags.

### 6100 Maintenance and repair expenses, replacement of movable tangible assets

Replacing a worn belt for CHF 45 restores a saw to its previous condition. A major upgrade that increases production capacity for several years requires a separate assessment of whether to record an asset.

### 6105 Leasing expense for movable tangible assets

A monthly fee for using a rented saw can be a leasing expense. If the agreement instead finances an asset recognized by the shop, distinguish repayment of the [lease liability](./liabilities-and-equity#current-borrowing) from interest.

### 6200 Vehicle and transportation expenses

Fuel and transport charges measure the cost of moving furniture. If a delivery route uses 10 litres of fuel at CHF 1.80 per litre, the fuel cost is CHF 18, regardless of the fee charged to the customer.

### 6260 Leasing expense and rental of vehicles

Hiring a van for CHF 90 gives the shop access to the vehicle. Keep this rental charge separate from the CHF 18 of fuel. Together they cost CHF 108 for the day.

### 6300 Insurance expense

Insurance expense measures coverage used during the period. Of a CHF 360 premium covering three equal months, CHF 120 belongs to each month. The unused portion remains a [prepaid expense](./assets#prepayments).

### 6400 Energy and disposal expenses {#energy-and-disposal}

The showroom consumes electricity even when no furniture is produced. For a CHF 20 January bill paid in February, [record the expense and payable](./liabilities-and-equity#record-an-unpaid-bill) in January. The February payment settles the debt.

### 6500 Administrative expense

Postage and office supplies support administration. Separating them from delivery costs lets the shop distinguish mailing an invoice from transporting the furniture.

### 6570 IT and computing expenses, including leasing

A monthly software subscription pays for access during the month. Buying a computer for several years of use instead raises the question of [equipment and depreciation](./assets#straight-line-depreciation).

### 6600 Advertising expense

A newspaper runs an advertisement in January and invoices CHF 80 in February. The shop received the advertising service in January. The date of any resulting sale does not determine the expense period.

### 6700 Other operational expense

Use this account for ordinary operating costs without a more specific heading, such as a trade association fee. Check the purpose of the charge first so that recurring costs remain comparable.

### 6800 Depreciation and value adjustments on capital assets items

In the [tool example](./assets#straight-line-depreciation), the first month’s charge is CHF 33.33. This account shows the expense for the period. Account 1519 accumulates the credits that reduce the reported value of the equipment.

### 6900 Financial expense

A CHF 105 loan payment includes CHF 100 of principal and CHF 5 of interest. Only the CHF 5 cost of borrowing reduces profit. The other CHF 100 reduces the loan liability.

### 6950 Financial income

Interest earned on a deposit increases financial income. If the shop earns CHF 8 in the same month that it incurs CHF 5 of interest, the net financial result is CHF 3.

```python
interest_earned, interest_incurred = 8, 5
print(interest_earned - interest_incurred)  # 3
```

This calculation uses positive amounts in francs for both inputs. The principal repayment does not enter the calculation.

<!--@include: ../examples/end.md-->
