# Other operating expenses, depreciations and value adjustments, financial result

- [Rent and associated expenses](#debits-and-credits)
- Maintenance and repair expenses, replacement of movable tangible assets
- Leasing expense for movable tangible assets
- Vehicle and transportation expenses
- Leasing expense and rental of vehicles
- Insurance expense
- [Energy and disposal expenses](./liabilities-and-equity#record-an-unpaid-bill)
- Administrative expense
- IT and computing expenses, including leasing
- Advertising expense
- Other operational expense
- [Depreciation and value adjustments on capital assets items](./assets#straight-line-depreciation)
- Financial expense
- Financial income

## Debits and credits

A ledger keeps one business’s accounts together. Bank tracks available cash. Rent tracks how much the business spends on its space.

Paying CHF 120 in rent increases an expense and reduces cash. EZstorages records the rent as a debit (+) and the bank payment as a credit (−).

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

## Chart of accounts

This lesson calls [Cash at bank (incl. Postfinance)](./assets#cash-and-cash-equivalents) and **Rent and associated expenses** simply Bank and Rent.

[Open a practice ledger](#open-a-temporary-ledger), then give each account a unique text code.

<Flow :steps="[['Cash', 'Bank', 'bank'], ['Expense', 'Rent', 'bill']]" operators="+" />

```python
from ezstorages import schemas

bank = await accounting.create_account(code="bank", name="Bank", kind="cash")
rent_config = schemas.AccountConfig(code="rent", name="Rent", kind="expense")
rent = await accounting.create_account(rent_config)
for account in await accounting.chart():
    print(account.name)  # Bank, then Rent
```

`create_account()` accepts fields directly or an `AccountConfig` you can reuse across ledgers. Both forms return an `Account` linked to this ledger. Use a unique code of 1–255 characters.

## Cost centers

Each building has its own ledger. Tag rent with the wing that used the space, then check the east wing’s total.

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

`journal(east)` returns whole entries. Balances count only East lines.

<!--@include: ../examples/start.md-->

<!--@include: ../examples/end.md-->

<!--@include: ../examples/storage.md-->
