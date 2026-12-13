::: details Python: Dec 31 · Deposit CHF 1,000

Debit Bank and credit Capital. The date sets the period; the key identifies retries.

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
:::
