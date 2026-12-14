# Introduction

EZstorages is a Python library for adding double-entry accounting to an application. It keeps a **ledger**, a history of financial changes grouped into categories called **accounts**.

For each account, you can check the current total, called its **balance**, and trace it back to individual transactions.

## Why keep a ledger?

Imagine you are building an application for a bicycle repair shop. It tracks repair orders and tool rentals. A customer pays €80 for a completed repair. Another leaves a refundable €50 deposit for a tool.

The application records €130 in payments, but the shop has earned only €80. It owes the other €50 to the customer.

With **double-entry accounting**, each payment records two related changes. The deposit increases both the cash in the drawer and the amount the shop owes. Returning the deposit reduces both amounts without changing repair income.

## Why use EZstorages?

Suppose your application marks a deposit as refunded, then crashes before it updates the cash balance. The rental record and the accounts now disagree.

EZstorages lets you save a business record and its financial changes in one database transaction. Either the database saves both or it saves neither.

Your application decides what each event means and which accounts it affects. EZstorages handles the bookkeeping:

- It checks that the two sides of each entry balance.
- It calculates account balances from the recorded history.
- It recognizes a repeated request when you reuse the same identifier and details.
- It lets you correct a mistake while preserving the original entry.

## Getting started

For a script, `Ledger()` creates a temporary database in memory. For an existing application, pass its database session to the ledger. EZstorages supports SQLite and PostgreSQL.

### Installation

Use Python 3.12 or later. Python includes the SQLite driver.

```sh
pip install ezstorages
```

Start with [Ledger and accounts](./books) to record the shop’s two payments in Python. If you already know double-entry accounting, see [Application integration](./integration) to save a payment alongside its ledger entry.
