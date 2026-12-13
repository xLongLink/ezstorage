##### Record an unpaid bill

The shop used CHF 20 of electricity in January and will pay in February. Debit the January expense and credit a **payable**, a liability for the amount owed to the supplier. The credit appears as −20.00 in EZstorages. Bank is unchanged because the shop has not yet paid.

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
