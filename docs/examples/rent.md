::: details Python: Jan 10 · Pay CHF 120 rent

Debit Rent and credit Bank. Capital stays unchanged.

```python
from datetime import date

rent = accounting.create_account(code="rent", name="Rent", kind="expense")
payment = accounting.transfer(
    debit=rent,
    credit=bank,
    amount="120.00",
    date=date(2026, 1, 10),
    key="rent",
    description="January rent",
)
print(accounting.balance(bank))  # 880.00
```
:::
