# Balanced postings

A **posting** records a [debit or credit](./books#debits-and-credits) in one account. A **journal entry** groups the postings for one transaction with its date and purpose. Total debits must equal total credits in the [same currency](./amounts#foreign-amounts).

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

EZstorages records debits as positive and credits as negative. In [cents](./amounts), the postings sum to zero: `7,500 − 6,000 − 1,500 = 0`.

```python
settlement = ledger.post(
    date=date(2026, 1, 3),
    description="Refund less fee",
    postings=[("deposits", 7_500), ("bank", -6_000), ("fees", -1_500)],
)
print(bank.balance())               # 500
print(ledger["deposits"].balance())  # 0
```

Bank now holds EUR 5 and [Reserve still holds EUR 10](./reports).
