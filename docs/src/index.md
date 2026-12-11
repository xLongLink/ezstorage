# ezstorage

An embeddable asynchronous double-entry accounting engine for Python.
Use it inside your application's SQLAlchemy sessions and transactions.

## What it does

- Independent ledgers and ledger-local account codes.
- Balanced, idempotent journal posting.
- Exact two-decimal monetary amounts.
- Typed journal and trial-balance reports.
- PostgreSQL persistence with host-managed migrations.

```python
from ezstorage import Accounting, schemas

async with session.begin():
    accounting = Accounting(session, ledger_id, actor="user:42")
    balances = await accounting.trial_balance(schemas.ReportFilter(end=report_date))
```

The application supplies `session`, an authorized `ledger_id`, and `report_date`.
The ledger must already exist.

## Start here

[Getting started](./getting-started.md) covers installation, schema setup, and a
complete first posting. See the [API reference](./api.md) for public types and
methods.

## Scope

Requires Python 3.12+ and PostgreSQL. SQLite is not supported.
This is an initial implementation and has not been published to PyPI.

Your application owns authentication, ledger authorization, currency metadata,
account display names, migrations, and closed-date policies. ezstorage scopes
queries to a ledger; it does not grant or check user permissions.

Use one currency per ledger. Only currencies compatible with two-decimal
accounting are supported.
