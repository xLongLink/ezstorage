# Non-operational, extraordinary, non-recurring or prior-period expenses and income

Suppose this year’s expenses rose sharply. Before using them to plan next year’s budget, the owner needs to know whether the increase came from normal operations or an unusual event.

The Swiss SME chart separates **non-operating items**, which arise outside ordinary business activities, from **non-recurring items**, which the business does not expect to repeat regularly. These distinctions answer different questions: what caused the amount, and how often is it likely to occur? This class also includes direct taxes and items relating to earlier accounting periods.

<Concept src="/non-operating-results.webp" alt="A worker clears muddy floodwater from the shop floor while chairs sit on a raised bench above the water.">
  The shop records cleanup after a rare flood as a <strong>one-off expense</strong>. It reduces this year’s profit but stays separate from routine cleaning costs.
</Concept>

## Accounts in this class

### 8000 Non-operational expense

Suppose the shop owns a plot of land unrelated to its furniture business and pays CHF 70 for its upkeep. If the land is held outside operations, the cost belongs here even if the shop pays it every year.

### 8100 Non-operational income

The same plot earns CHF 100 from a temporary right of access. The net contribution is CHF 100 − CHF 70 = CHF 30. Unlike the [room in the operating building](./non-core-business#measure-a-secondary-activity), the plot has no role in the shop’s operations.

### 8500 Extraordinary, non-recurring or prior-period expense {#separate-a-one-off-expense}

An expense can relate to the shop’s premises yet arise from an exceptional event. Consider a separate January ledger without the land transactions above.

The shop pays CHF 80 for uninsured flood cleanup in addition to CHF 120 in regular rent. In this example the owner classifies the cleanup as non-recurring because the flood was exceptional. A [secondary activity](./non-core-business) such as renting out a room, by contrast, may recur every month.

With no income in this exercise, the shop’s result is CHF 0 − (CHF 120 + CHF 80) = −CHF 200. Record the cleanup in a separate expense account so readers can identify the CHF 80 without excluding it from the loss.

<Flow :steps="[['Shop rent', '120', 'building'], ['One-off cost', '80', 'bill'], ['Expenses', '200', 'book']]" operators="+=" />

<!--@include: ../examples/shop.md-->

```python
from ezstorage import reports

cleanup = await accounting.create_account(code="flood-cleanup", kind="expense")
await accounting.transfer(
    debit=cleanup,
    credit=bank,
    amount="80",
    date=date(2026, 1, 20),
    key="flood:cleanup",
    description="One-off flood cleanup",
)
result = reports.income_statement(await accounting.trial_balance())
print(await accounting.balance(cleanup))  # 80.00
print(result.total_expenses)  # 200.00
print(result.net_income)  # -200.00
```

`income_statement()` groups both accounts as expenses. Use the individual balance to explain the one-off amount. For an incorrect entry in a locked period, see [corrections](./accounts#corrections).

### 8510 Extraordinary, non-recurring or prior-period income

Change one assumption: an insurer accepts a CHF 50 claim for the cleanup in the same period. Once the shop is entitled to the compensation, it can record the income separately so the full cleanup cost remains visible.

```python
compensation = 50
print(result.net_income + compensation)  # -150.00
```

The hypothetical recovery reduces the loss from CHF 200 to CHF 150. The calculation does not post a claim to the uninsured shop’s ledger.

### 8900 Direct taxes

Direct taxes include corporate income tax. If a company incurs CHF 300 of tax on a profit before tax of CHF 2,000, profit after tax is CHF 1,700. The unpaid amount is a [liability](./liabilities-and-equity#other-current-liabilites). The CHF 300 is given here, not calculated from a statutory rate.

<!--@include: ../examples/end.md-->
