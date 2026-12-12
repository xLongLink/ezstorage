# The accounting equation

**Assets = liabilities + equity.** What the business owns equals what it owes plus the owners’ share.

After paying CHF 120 rent from a CHF 1,000 deposit, the business has CHF 880 and no debts. All CHF 880 belongs to the owner.

<Flow :steps="[['Assets · Bank', '880', 'bank'], ['Liabilities · Debt', '0', 'bill'], ['Equity', '880', 'wallet']]" operators="=+" />

```python
bank = 1000 - 120
debt = 0
equity = bank - debt
print(equity)  # 880
```

## Borrow CHF 200

The loan adds cash and debt equally. The owner’s share stays the same.

<Flow :steps="[['Bank', '1,080', 'bank'], ['Loan', '200', 'bill'], ['Equity', '880', 'wallet']]" operators="=+" />

```python
bank += 200
debt += 200
print(bank - debt)  # 880
```
