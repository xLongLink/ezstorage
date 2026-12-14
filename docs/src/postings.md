---
sketchTables: true
---

# Journal entries

A **posting** records a [debit or credit](./books#debits-and-credits) in one account. A **journal entry** groups the postings for one transaction with its date and purpose. Total debits must equal total credits in the ledger’s [base currency](./books#major-and-minor-units).

## Transfer between accounts

On 2 January 2026, move EUR 10 of the [EUR 75 deposit](./books#record-a-first-entry) to Reserve. Both accounts hold cash, so total cash stays at EUR 75.

```mermaid
flowchart LR
    bank("Bank · Credit EUR 10<br/>EUR 75 → EUR 65") --> reserve("Reserve · Debit EUR 10<br/>EUR 0 → EUR 10"):::output
```

Continue in the same Python session as the [first entry](./books#record-a-first-entry).

```python
bank.credit(debit="reserve", amount=1_000, date=date(2026, 1, 2), description="Transfer to reserve")
print(bank.balance())              # 6500
print(ledger["reserve"].balance())  # 1000
```

## Split a credit

On 3 January, you earn a EUR 15 fee and refund the remaining EUR 60. This **compound entry** uses more than two postings to clear the full deposit liability.

```mermaid
flowchart LR
    deposits("Deposits<br/>Debit EUR 75") -->|Refund| bank("Bank<br/>Credit EUR 60"):::output
    deposits -->|Income| fees("Fees<br/>Credit EUR 15"):::output
```

EZstorages records debits as positive and credits as negative. In cents, the postings sum to zero: `7,500 − 6,000 − 1,500 = 0`.

```python
settlement = ledger.post(
    date=date(2026, 1, 3),
    description="Refund less fee",
    postings=[("deposits", 7_500), ("bank", -6_000), ("fees", -1_500)],
)
print(bank.balance())               # 500
print(ledger["deposits"].balance())  # 0
```

## Close a period

A **closed period** is a date range that blocks new entries. Review the [trial balance](./reports#read-the-trial-balance) and record adjustments before closing.

In EZstorages, closing 1–31 January includes both dates. The engine checks the entry’s accounting date, not the day you submit it. An [identical retry](./api#retry-the-same-event) still succeeds because it creates no new entry.

```python
ledger.close_period(date(2026, 1, 1), date(2026, 1, 31))
```

## Reverse an entry

Suppose you discover after closing January that you recorded the [3 January settlement](#split-a-credit) by mistake. No refund occurred and no fee was earned.

A **reversal** exchanges the original debits and credits. Posting it on 1 February preserves the January record and corrects the balances in February.

| Account | 3 January | 1 February |
| --- | ---: | ---: |
| Deposits | Debit EUR 75 | Credit EUR 75 |
| Bank | Credit EUR 60 | Debit EUR 60 |
| Fees | Credit EUR 15 | Debit EUR 15 |

```python
ledger.reverse(settlement.id, date=date(2026, 2, 1), description="Cancel incorrect settlement")
print(bank.balance())               # 6500
print(ledger["deposits"].balance())  # -7500
print(ledger["fees"].balance())      # 0
```

Bank rises from EUR 5 to EUR 65. The business again owes EUR 75 and shows no fee income.
