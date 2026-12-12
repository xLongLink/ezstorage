# Accounting glossary

## Account and chart of accounts

An **account** tracks one category, such as Bank or Rent expense. The
[chart of accounts](./ledger#chart-of-accounts) lists all accounts in one ledger.
The account code identifies a row in the chart. Its `kind` tells reports how to group it.

## Balance and trial balance

A **balance** is the sum of signed amounts on one account. A
[trial balance](./reports#trial-balance) shows every account side by side.
Equal debit and credit totals show that entries balance. They cannot tell you
whether a payment used the right account.

## Cost center

A [cost center](./ledger#cost-centers) labels a posting, for example `east`
for one wing of a building. Use it to compare expenses within a ledger.

## Debit and credit

A **debit** is the positive side of an entry. A **credit** is the negative side.
Both can represent increases: a sale increases Bank with a debit and Sales
with a credit. See [which side increases each account](./guide#debits-and-credits).

## Equity

What belongs to the owners after subtracting liabilities from assets.
If a building is worth CHF 500,000 and its mortgage is CHF 300,000, the
owners have CHF 200,000 in [equity](./statements#balance-sheet).

## Fiscal period

A date range used to report activity. [Closing a period](./ledger#fiscal-periods-and-corrections)
locks both boundary dates and all dates between them.

## Idempotency key

A reference such as `invoice:1042` that identifies a single event in one ledger.
Reuse it with the same data to [retry a request](./posting#idempotent-retries)
without counting the event twice.

## Journal entry and posting

A **journal entry** records one event. Each **posting** is one signed line
on an account. A [compound journal](./posting#compound-journals) can split a
receipt between revenue and tax.

## Ledger and general ledger

A **ledger** is one independent set of books. The [general ledger](./statements#general-ledger)
is a report that groups entries by account and shows the running balance.

## Minor unit

The smallest amount used in a calculation. For CHF, one minor unit is
CHF 0.01. Pass `"12.34"` to post 1,234 minor units. See [amounts](./posting#amounts).

## Profit and loss

The [income statement](./statements#income-statement), also called the P&L,
shows income minus expenses for a period. A negative result is a loss.

## Reconciliation

[Bank reconciliation](./statements#bank-reconciliation) compares the bank's
statement with your records. An unmatched fee might be missing from your books.

## Reversal

An equal and opposite journal linked to an earlier entry. Use a
[reversal](./posting#corrections) to undo a payment while retaining its history.
