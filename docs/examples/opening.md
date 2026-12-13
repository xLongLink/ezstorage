## Record the opening balance

On December 31, the owner puts CHF 1,000 into the business. The deposit increases both cash and the owner’s capital.

<Flow :steps="[['Dec 31 · Capital', '−1,000', 'wallet'], ['Bank', '+1,000', 'bank']]" />

```python
bank = await accounting.create_account(code="bank", name="Bank", kind="cash")
capital = await accounting.create_account(code="capital", name="Capital", kind="equity")
await accounting.transfer(
    debit=bank,
    credit=capital,
    amount="1000.00",
    date=date(2025, 12, 31),
    key="capital",
    description="Owner deposit",
)
```
