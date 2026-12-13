**Pay January rent**

The shop pays CHF 120 for January’s use of the premises on January 10. Debit Rent to record the expense and credit Bank to reduce cash. The payment leaves CHF 880 in Bank and does not change the amount the owner contributed.

<Flow :steps="[['Deposit', '1,000', 'wallet'], ['Rent', '120', 'building'], ['Bank', '880', 'bank']]" operators="−=" />

```python
rent = await accounting.create_account(code="rent", name="Rent", kind="expense")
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
