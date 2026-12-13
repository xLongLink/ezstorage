### Record an unpaid bill

January electricity costs CHF 20. Record the expense in January, even though the business pays in February.

<Flow :steps="[['Electricity · debit', '+20', 'bill'], ['Payable · credit', '−20', 'book']]" operators="+" />

```python
power = await accounting.create_account(code="power", name="Power", kind="expense")
payable = await accounting.create_account(
    code="payable", name="Payable", kind="liability"
)
await accounting.transfer(
    debit=power,
    credit=payable,
    amount="20.00",
    date=date(2026, 1, 31),
    key="power:jan",
    description="January electricity",
)
print(await accounting.balance(payable))  # -20.00
```
