# Adjusting entries

An adjusting entry puts income or expenses in the period they belong to. Cash can move later.

The [example ledger](#open-a-temporary-ledger) starts with a CHF 1,000 deposit and CHF 120 rent.

<!--@include: ../examples/bill.md-->

## Check January’s result

The business paid CHF 120 rent from its CHF 1,000 deposit. The unpaid bill brings expenses to CHF 140 without taking more cash from the bank.

<Flow :steps="[['Rent', '120', 'building'], ['Electricity', '20', 'power'], ['Expenses', '140', 'book']]" operators="+=" />

```python
from ezstorages import reports

balances = await accounting.trial_balance()
print(reports.income_statement(balances).net_income)  # -140.00
print(await accounting.balance(bank))  # 880.00
```

## Pay the bill in February

Clear the debt. Charging electricity again would count the expense twice.

<Flow :steps="[['Bank', '880', 'bank'], ['Payment', '20', 'power'], ['Bank', '860', 'bank']]" operators="−=" />

```python
await accounting.transfer(
    debit=payable,
    credit=bank,
    amount="20.00",
    date=date(2026, 2, 5),
    key="payment:power:jan",
    description="Pay January electricity bill",
)
print(await accounting.balance(payable))  # 0.00
print(await accounting.balance(bank))  # 860.00
```

## Straight-line depreciation

In March the business buys a tool for CHF 110. It expects to sell it for CHF 10 after three months. Depreciation spreads the cost of using the tool across those months.

<Flow :steps="[['Cost', '110', 'bill'], ['Resale value', '10', 'cash'], ['To allocate', '100', 'book']]" operators="−=" />

```python
from ezstorages import calculations

tool = await accounting.create_account(code="1500", name="Tool", kind="asset")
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

### Post each charge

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
    code="6200", name="Depreciation", kind="expense"
)
accumulated = await accounting.create_account(
    code="1590", name="Accumulated depreciation", kind="asset"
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
