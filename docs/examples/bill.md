<strong id="record-an-unpaid-bill">Unpaid bill.</strong> January electricity costs CHF 20, payable in February. Credit a **payable** (debt to the supplier) instead of Bank.

<Equation :terms="[['Power', '+20'], ['Payable', '−20'], ['Sum', '0']]" operators="+=" />

::: details Python: Record January electricity

```python
from datetime import date

power = accounting.create_account(code="power", name="Power", kind="expense")
payable = accounting.create_account(code="payable", name="Payable", kind="liability")
accounting.transfer(
    debit=power,
    credit=payable,
    amount="20.00",
    date=date(2026, 1, 31),
    key="power:jan",
    description="January electricity",
)
print(accounting.balance(payable))  # -20.00
```
:::
