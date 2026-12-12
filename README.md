# EZstorages

Record payments and track balances in Python.

[Documentation](https://xlonglink.github.io/ezstorage/)

## Getting started

Requires Python 3.12+.

```sh
python -m pip install "ezstorages>=0.1.1"
```

[Accounting basics](https://xlonglink.github.io/ezstorage/guide.html) ·
[First Python example](https://xlonglink.github.io/ezstorage/getting-started.html)

## Integration

Version 0.1.0 replaced the 0.0.x storage handler with the accounting API.
From 0.1.1, use `from ezstorages import Accounting` instead of `from ezstorage import Accounting`.

Positive amounts are debits; negative amounts are credits. The host must
authenticate users and authorize ledger access before constructing `Accounting`.
EZstorages scopes data to the selected ledger but does not check user permissions.
Use two-decimal currencies. Foreign postings retain the original amount and
currency; all entries balance in the ledger's base currency. See
[calculations](docs/src/calculations.md), [periods and corrections](docs/src/ledger.md),
[financial reports](docs/src/statements.md), and [console output](docs/src/console.md).

Use `ezstorages.models.Base.metadata` as your Alembic `target_metadata`.
Alembic accepts a sequence of metadata objects when including host tables.
Your project generates, reviews, stores, and applies its own migrations.
EZstorages ships no migration revisions and never changes the schema at runtime.
See [database setup](docs/src/database.md) for host-owned SQLite connections
and LongLink integration.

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
uv run python -m pytest
uv build
```

SQLite tests run locally. Set `DATABASE_URL` to an asyncpg URL for a disposable
PostgreSQL database to run the full suite. License: [Apache-2.0](LICENSE).
