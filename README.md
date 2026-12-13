# EZstorages

EZstorages is a double-entry accounting engine for Python. One database
holds one set of books. A standalone application or LongLink Solution decides
what it accounts for: a company, restaurant, building, project or another entity.

[Documentation](https://xlonglink.github.io/ezstorage/)

## Getting started

Requires Python 3.12+.

```sh
python -m pip install "ezstorages>=0.1.1"
```

[First entry](docs/src/api.md#synchronous-script) ·
[Host integration](docs/src/integration.md) ·
[Optional Swiss SME lessons](docs/src/swiss.md)

## Using EZstorages

The host authorizes access, selects the database, defines accounts and maps
events to postings. EZstorages checks and records balanced entries, preserves
history, handles retries and period locks, and calculates reports.

For a [synchronous script](docs/src/api.md#synchronous-script), use
`from ezstorage import Accounting, run`. Pass a regular function to
`run(url, operation, actor="owner")` and call methods without `await`.

For an [async session](docs/src/api.md#async-application), use `from ezstorage.asyncio import Accounting, database`.
Bind `Accounting(session, actor="owner")` to the authorized database.
Call `initialize(currency="EUR")` once per new database to start with an empty chart. Reopen the same
database to continue working with its accounts and entries.

Positive amounts are debits; negative amounts are credits.
Use two-decimal currencies. Foreign postings retain the original amount and
currency; all entries balance in the ledger's base currency.

See [database setup](docs/src/api.md#database-setup) for connections and migrations, and
[reopen a ledger](docs/src/api.md#reopen-a-ledger) for reading saved entries.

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
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run python -m pytest
uv build
```

SQLite tests run locally. Set `DATABASE_URL` to a disposable PostgreSQL database
to run the full suite. License: [Apache-2.0](LICENSE).
