---
title: "Balances and periods"
section: Fundamentals
order: 4
---

```mermaid
flowchart TD
    periods[Periods]:::primary --> open[Open]
    periods --> closed[Closed]
```

## Periods

A **period** is a range of dates. `start` and `end` include both dates.

```python
cash.balance(start="2026-01-06", end="2026-01-07")  # 0.00
```

## Trial balance

A **trial balance** lists each account’s total debits, total credits and net balance. Total debits must equal total credits.

```python
for row in ledger.balance(start="2026-01-02", end="2026-01-02"):
    print(row.account, row.debit, row.credit, row.net)
# cash 80.00 0.00 80.00
# repairs 0.00 80.00 -80.00
```

## Closed periods

A **closed period** prevents new entries dated within that period. Close January after checking the entries against the receipts.

```python
ledger.close_period("2026-01-01", "2026-01-31")
for period in ledger.closed_periods():
    print(period.start, period.end)  # 2026-01-01 2026-01-31
```
