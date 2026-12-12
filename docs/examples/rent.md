## Pay January rent

On January 10, the business pays CHF 120 to its landlord. Bank falls by the same amount that Rent increases.

<Flow :steps="[['Deposit', '1,000', 'wallet'], ['Rent', '120', 'building'], ['Bank', '880', 'bank']]" operators="−=" />

```python
rent = await accounting.create_account(code="6000", name="Rent", kind="expense")
payment = await accounting.transfer(
    debit=rent,
    credit=bank,
    amount="120.00",
    date=date(2026, 1, 10),
    key="rent",
    description="January rent",
)
print(await accounting.balance(bank))  # 880.00
```
