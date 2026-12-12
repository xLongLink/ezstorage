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

## Using EZstorages

Version 0.1.0 replaced the 0.0.x storage handler with the accounting API.
From 0.1.1, use `from ezstorages import Accounting` instead of `from ezstorage import Accounting`.

Positive amounts are debits; negative amounts are credits.
Check user permissions before opening a ledger.
Use two-decimal currencies. Foreign postings retain the original amount and
currency; all entries balance in the ledger's base currency. See
[calculations](docs/src/calculations.md), [periods and corrections](docs/src/ledger.md),
[financial reports](docs/src/statements.md), and [console output](docs/src/console.md).

See [database setup](docs/src/database.md) for storage and migrations.

## Errors

Catch `exceptions.AccountingError` for invalid accounting input or state.
`exceptions.IdempotencyError` distinguishes conflicting retries and derives from
`AccountingError`.
Schema failures raise `ValidationError`. Database errors pass through unchanged.

Cancellation during a database query can invalidate the connection. Roll back
the entire transaction before retrying. Retry the complete operation with
the same keys and actor.

## Operations

```sh
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run python -m pytest
uv build
```

SQLite tests run locally. Set `DATABASE_URL` to a disposable PostgreSQL database
to run the full suite. License: [Apache-2.0](LICENSE).
