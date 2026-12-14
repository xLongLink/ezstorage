# Introduction

EZstorages is a Python library for double-entry accounting. It organizes financial transactions in a ledger, a record of activity across accounts. Each transaction affects at least two accounts. For example, a cash sale increases both cash and sales income. EZstorages checks that total debits equal total credits for every transaction. You can review the history of each account, check balances and generate reports for a specific period. You can use the library in a standalone script or integrate it into an existing Python application.

## Why build another accounting library?

An existing accounting application may be a good fit if you need ready-made tools for invoicing, payroll or tax filing. EZstorages is for Python applications that already manage their own business records and need a ledger in the same database.

For example, a booking system can save a customer’s deposit and its ledger entry in one database transaction. If either step fails, the database rolls back both changes. The booking system keeps its own payment rules without having to synchronize records with a separate accounting service.
