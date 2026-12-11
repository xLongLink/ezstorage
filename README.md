# ezstorage

An embeddable Python double-entry accounting engine. Distribution:
`ezstorage`; imports: `ezstorage`.

[Documentation](https://xlonglink.github.io/ezstorage/)

## What it does

- Independent ledgers, flat accounts, and exact money with two decimal places.
- Caller-owned asynchronous SQLAlchemy sessions and transactions.
- Idempotent single-currency posting.
- Typed `journal()` and `trial_balance()` reports with
  `ReportFilter(start=..., end=...)`.

This is an initial implementation, not a claim of production readiness.

## Getting started

Requires Python 3.12+ and PostgreSQL. The package includes the asyncpg driver.
SQLite is not supported. The package has not been published.

```sh
uv sync --locked
```

```python
from datetime import date
from uuid import uuid4
from ezstorage import Accounting, schemas

ledger_id = uuid4()
async with session.begin():  # session is provided by your application
    accounting = Accounting(session, ledger_id, actor="user:42")
    await accounting.create_ledger()
    cash = await accounting.create_account(schemas.AccountConfig(code="1000"))
    capital = await accounting.create_account(schemas.AccountConfig(code="3000"))
    entry = await accounting.post(
        schemas.Journal(
            date=date(2026, 1, 1),
            key="capital:1",
            description="Initial capital",
            postings=(schemas.Posting(account_id=cash.id, amount="1000.00"), schemas.Posting(account_id=capital.id, amount="-1000.00")),
        )
    )
    balances = await accounting.trial_balance(schemas.ReportFilter(end=date(2026, 1, 31)))
```

Positive amounts are debits; negative amounts are credits. The host must
authenticate users and authorize ledger access before constructing `Accounting`.
ezstorage scopes data to the selected ledger but does not check user permissions.
Only currencies compatible with two-decimal accounting are supported.
The host owns currency and account display names and must keep each ledger's
postings in one currency.
The host must enforce any closed-date or backdating policy.
Reports cover all accounts in the ledger. For one account's balance, select its
row from the tuple returned by `trial_balance()` and read `net`. Each row includes
`account`, `debit`, `credit`, and `net`; there are no ledger-wide totals.
Net amounts are debit-positive; rounding belongs to the caller.
Record corrections as ordinary balanced journals.
ezstorage does not link corrections or limit how often they can be posted.

Use `ezstorage.models.Base.metadata` as your Alembic `target_metadata`.
Alembic accepts a sequence of metadata objects when including host tables.
Your project generates, reviews, stores, and applies its own migrations.
ezstorage ships no migration revisions and never changes the schema at runtime.
This MVP targets fresh accounting schemas; no legacy-schema upgrade path is provided.

## Errors

Catch `exceptions.AccountingError` for invalid accounting input or state.
`exceptions.IdempotencyError` distinguishes conflicting retries and derives from
`AccountingError`.
Pydantic schema failures retain `ValidationError`; database failures retain
their native SQLAlchemy exception types.

Cancellation during a database query can invalidate the connection. Roll back
the entire host transaction before retrying; earlier uncommitted host and
accounting writes are lost. Retry the complete host operation with stable keys
and actor identities.

## Operations

```sh
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run pytest
uv build
```

Database tests require `DATABASE_URL` pointing to a disposable PostgreSQL database.
See [contributing](CONTRIBUTING.md). License: [Apache-2.0](LICENSE).
