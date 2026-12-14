# Books and accounts

An **accounting entity** is a company, project or other unit that keeps its own records. Its **ledger** groups transactions by account.

## Choose account codes

An **account** tracks one category, such as money in the bank. The **chart of accounts** lists these categories and their identifying codes.

## Debits and credits

**Debit** and **credit** are the two sides of an entry. Which side increases a balance depends on the account:

| Account type | Debit | Credit |
| --- | --- | --- |
| Assets and expenses | Increase | Decrease |
| Liabilities, equity and income | Decrease | Increase |

## Record a first entry

On 1 January 2026, a customer pays a refundable EUR 75 deposit. The money in the bank is an asset. The obligation to repay it is a liability, not income.

```mermaid
flowchart LR
    payment("EUR 75 deposit") --> bank("Bank · Asset<br/>Debit EUR 75"):::output
    payment --> deposits("Deposits · Liability<br/>Credit EUR 75"):::output
```

Both balances increase by EUR 75. The [entry balances](./postings) because the debit equals the credit.
