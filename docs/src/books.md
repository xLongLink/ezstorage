---
title: "Ledger and accounts"
section: Fundamentals
order: 2
guide:
  title: "Fundamentals"
  description: "Record payments and expenses, correct mistakes and check balances."
---

## Ledger

```mermaid
flowchart TD
    ledger[Ledger]:::primary --> accounts[Accounts]
    ledger --> journal[Journal]
    ledger --> periods[Periods]
```

A **ledger** is a record of a business’s transactions, grouped by account.

```python
from ezstorages import Ledger

ledger = Ledger()  # Ledger(database='sqlite')
```

## Accounts

```mermaid
flowchart TD
    accounts[Accounts]:::primary --> cash[Cash]
    accounts --> bank[Bank]
    accounts --> repairs[Repairs]
    accounts --> rent[Rent]
```

An **account** tracks financial changes in one category. The cash account tracks money received and paid.

```python
cash = ledger["cash"]
repairs = ledger["repairs"]
print(cash)  # Account(code='cash', balance=0.00)
```

## Postings

A **posting** is a debit or credit to one account.

- A **debit** increases assets and expenses.
- A **credit** increases liabilities, equity and income.

Total debits must equal total credits.

| Account | Debit | Credit |
| --- | ---: | ---: |
| Cash | €80.00 | |
| Repairs | | €80.00 |
| **Total** | **€80.00** | **€80.00** |

### Today's transaction

```python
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
