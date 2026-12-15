# Ledger and accounts

## Ledger

A **ledger** is a record of a business’s transactions, grouped by account.

```python
from ezstorages import Ledger

ledger = Ledger()
print(ledger)  # Ledger(database='sqlite')
```

## Accounts

An **account** tracks financial changes in one category. The cash account tracks money received and paid.

```python
cash = ledger["cash"]
repairs = ledger["repairs"]
print(cash)  # Account(code='cash', balance=0.00)
```

## Credits & Debits

A **debit** increases assets and expenses. It decreases liabilities, equity and income.

A **credit** increases liabilities, equity and income. It decreases assets and expenses.

When a customer pays €80 for a repair, the shop records both sides:

- **Debit Cash:** The shop has €80 more in cash.
- **Credit Repairs:** The shop earned €80 in repair income.

### Today's transaction

```python
# Receive €80 for repairs
ledger += repairs >> cash(80.00)
print(cash.balance())  # 80.00
print(repairs.balance())  # -80.00
```

### Historical transaction

Use `@` for transactions dated in the past.

```python
ledger += (repairs >> cash(80.00)) @ "2026-01-02"
print(cash.balance())  # 80.00
print(repairs.balance())  # -80.00
```
