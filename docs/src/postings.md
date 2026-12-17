---
title: "Journal entries"
section: Fundamentals
order: 3
---

```mermaid
flowchart TD
    journal[Journal]:::primary --> entry[Repair payment]
    entry --> cash[Debit Cash €80]
    entry --> repairs[Credit Repairs €80]
```

## Journal

A **journal** lists transactions in date order. Each `Entry` groups the [postings](/ezstorage/books#postings) for one transaction.

```python
for entry in ledger.journal():
    print(entry)  # Entry(date='2026-01-02', postings=2)
```

## Find an entry

Use the payment’s unique identifier (`id`) to find it again.

```python
payment = repairs.journal()[0]
entry = ledger.entry(payment.id)
if entry is not None:
    print(entry.date)  # 2026-01-02
```

## Reversals

A **reversal** cancels an entry’s effect by exchanging its debits and credits. The journal keeps both entries.

```python
duplicate = ledger.record(repairs >> cash(80.00), date="2026-01-06")
ledger.reverse(
    duplicate.id,
    date="2026-01-07",
    description="Cancel duplicate payment",
)
print(cash.balance())  # 80.00
print(repairs.balance())  # -80.00
```
