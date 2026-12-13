# Non-operational, extraordinary, non-recurring or prior-period expenses and income

Which costs should the owner expect next year?

**Non-operating** describes the source: outside ordinary operations. **Non-recurring** describes frequency: unlikely to repeat regularly. A cost can be one, both or neither.

<Concept src="/non-operating-results.webp" alt="A worker clears muddy floodwater from the shop floor while chairs sit on a raised bench above the water.">
  The shop records cleanup after a rare flood as a <strong>one-off expense</strong>. It reduces this year’s profit but stays separate from routine cleaning costs.
</Concept>

## Accounts in this class

- **8000 Non-operational expense** — Annual upkeep of land unrelated to the shop costs CHF 70.
- **8100 Non-operational income** — Access fees earn CHF 100, leaving CHF 30. Unlike the [rented room](./non-core-business#measure-a-secondary-activity), this land has no operating role.
- <strong id="separate-a-one-off-expense">8500 Extraordinary, non-recurring or prior-period expense</strong> — Keep unusual costs separate from routine rent.

In a separate January exercise, the shop pays CHF 80 after a rare flood. Unlike a recurring [secondary activity](./non-core-business), this cleanup is exceptional.

<Equation :terms="[['Shop rent', '120'], ['Cleanup', '80'], ['Expenses', '200']]" operators="+=" />

<!--@include: ../examples/shop.md-->

::: details Python: Record the cleanup and calculate the loss

```python
from datetime import date
from ezstorage import reports

cleanup = accounting.create_account(code="flood-cleanup", kind="expense")
accounting.transfer(
    debit=cleanup,
    credit=bank,
    amount="80",
    date=date(2026, 1, 20),
    key="flood:cleanup",
    description="One-off flood cleanup",
)
result = reports.income_statement(accounting.trial_balance())
print(accounting.balance(cleanup))  # 80.00
print(result.total_expenses)  # 200.00
print(result.net_income)  # -200.00
```
:::

With no income, the loss is CHF 200. The separate account identifies the CHF 80 one-off cost. For errors in a locked period, see [corrections](./accounts#corrections).

- **8510 Extraordinary, non-recurring or prior-period income** — What if an insurer accepted a CHF 50 claim that month? Show compensation separately from cleanup costs.

```python
from ezstorage import money

compensation = money.decimal("50.00")
print(result.net_income + compensation)  # -150.00
```

This comparison reduces the loss to CHF 150 without posting anything to the uninsured shop’s ledger.

- **8900 Direct taxes** — Assume a corporate tax charge of CHF 300. Until paid, it is also a [liability](./liabilities-and-equity#other-current-liabilites).

<Equation :terms="[['Pre-tax', '2,000'], ['Tax', '300'], ['After tax', '1,700']]" operators="−=" />
