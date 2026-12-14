# Balanced postings

A **posting** records a [debit or credit](./books#debits-and-credits) in one account. A **journal entry** groups the postings for one transaction with its date and purpose. Total debits must equal total credits in the [same currency](./amounts#foreign-amounts).

## A transfer has two sides

On 2 January 2026, move EUR 10 of the [EUR 75 deposit](./books#record-a-first-entry) to Reserve. Both accounts hold cash, so total cash stays at EUR 75.

```mermaid
flowchart LR
    bank("Bank · Credit EUR 10<br/>EUR 75 → EUR 65") --> reserve("Reserve · Debit EUR 10<br/>EUR 0 → EUR 10"):::output
```

## A journal can have more than two sides

On 3 January, you earn a EUR 15 fee and refund the remaining EUR 60. This **compound entry** uses more than two postings to clear the full deposit liability.

```mermaid
flowchart LR
    deposits("Deposits<br/>Debit EUR 75") -->|Refund| bank("Bank<br/>Credit EUR 60"):::output
    deposits -->|Income| fees("Fees<br/>Credit EUR 15"):::output
```

The two credits total EUR 75, matching the debit. Bank now holds EUR 5 and [Reserve still holds EUR 10](./reports).
