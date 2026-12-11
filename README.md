# Blackhole

An embeddable Python double-entry accounting engine. Distribution:
`blackhole-accounting`; imports: `blackhole`.

## What it does

- Independent ledgers, flat accounts, and exact money with two decimal places.
- Caller-owned asynchronous SQLAlchemy sessions and transactions.
- Idempotent single-currency posting and linked reversals.
- Typed `journal()` and `trial_balance()` reports with
  `ReportFilter(start=..., end=..., account_id=...)`.

This is an initial implementation, not a claim of production readiness.

## Getting started

Requires Python 3.12+. PostgreSQL is the production target; SQLite is for local
development. The package is prepared for distribution but has not been published.

```sh
uv sync --locked
```

```python
from datetime import date
from uuid import uuid4
from blackhole import Accounting, schemas

ledger_id = uuid4()
async with session.begin():  # session is provided by your application
    accounting = Accounting(session, ledger_id, actor="user:42", grants=frozenset({ledger_id}))
    await accounting.create_ledger(schemas.LedgerConfig(name="Company", currency="USD"))
    cash = await accounting.create_account(schemas.AccountConfig(code="1000", name="Cash"))
    capital = await accounting.create_account(schemas.AccountConfig(code="3000", name="Capital"))
    entry = await accounting.post(
        schemas.Journal(
            date=date(2026, 1, 1),
            key="capital:1",
            description="Initial capital",
            postings=(schemas.Posting(account_id=cash.id, amount="1000.00"), schemas.Posting(account_id=capital.id, amount="-1000.00")),
        )
    )
    totals = await accounting.trial_balance(schemas.ReportFilter(end=date(2026, 1, 31)))
```

Positive amounts are debits; negative amounts are credits. Supply trusted grants
from your application's authorization layer. Blackhole does not authenticate users.
Only currencies compatible with two-decimal accounting are supported.
The host must enforce any closed-date or backdating policy.
For one account's balance, filter `trial_balance()` by `account_id` and read
`rows[0].net`. Net amounts are debit-positive; rounding belongs to the caller.

Use `blackhole.models.Base.metadata` as your Alembic `target_metadata`.
Alembic accepts a sequence of metadata objects when including host tables.
Your project generates, reviews, stores, and applies its own migrations.
Blackhole ships no migration revisions and never changes the schema at runtime.
This MVP targets fresh accounting schemas; no legacy-schema upgrade path is provided.

SQLite hosts must enable `PRAGMA foreign_keys=ON` on every connection before
transactions begin. Configure a `connect` listener on `engine.sync_engine`,
following [SQLAlchemy's SQLite guidance](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#foreign-key-support).

## Errors

Catch `exceptions.AccountingError` for invalid accounting input or state.
`exceptions.AccessError` and `exceptions.IdempotencyError` distinguish denied
ledger access and conflicting retries. Both derive from `AccountingError`.
Pydantic schema failures retain `ValidationError`; database failures retain
their native SQLAlchemy exception types.

## Operations

```sh
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run pytest -m 'not postgres'
uv run pytest -m postgres
uv build
```

PostgreSQL tests require `DATABASE_URL` pointing to a disposable database.
See [contributing](CONTRIBUTING.md). License: [Apache-2.0](LICENSE).



we need to remove code, like a lot. we need a minimal MVP that can be used
