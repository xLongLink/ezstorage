**Record the opening balance**

On December 31, create Bank and Capital and record the owner’s contribution. `transfer()` takes one positive amount and generates equal debit and credit postings. The `date` determines the accounting period; the `key` identifies this transaction if you need to submit it again.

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
print(await accounting.balance(bank))  # 1000.00
```
