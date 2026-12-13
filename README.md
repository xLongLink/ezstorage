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

[Books and accounts](docs/src/books.md) ·
[First entry](docs/src/books.md#record-a-first-entry) ·
[Host integration](docs/src/integration.md)

## Using EZstorages

The host authorizes access, selects the database, defines accounts and maps
events to postings. EZstorages checks and records balanced entries, preserves
history, handles retries and period locks, and calculates reports.

For a [synchronous script](docs/src/books.md#record-a-first-entry), use
`from ezstorage import Accounting, database`. Bind `Accounting(session, actor="owner")`
to a SQLAlchemy `Session` and call methods without `await`.

For an [async session](docs/src/api.md#async-application), use `from ezstorage.asyncio import Accounting, database`.
Bind `Accounting(session, actor="owner")` to an `AsyncSession` for the authorized database.
In both APIs, the host creates the schema and owns transactions and session cleanup.
Call `initialize(currency="EUR")` once per new database to start with an empty chart. Reopen the same
database to continue working with its accounts and entries.

Positive amounts are debits; negative amounts are credits.
Use two-decimal currencies. Foreign postings retain the original amount and
currency; all entries balance in the ledger's base currency.

See [database setup](docs/src/api.md#database-setup) for connections and migrations, and
[reopen a ledger](docs/src/api.md#reopen-a-ledger) for reading saved entries.

## Errors

Invalid accounting input, state and conflicting retries raise Python's
`ValueError`. Schema failures raise Pydantic's `ValidationError`.
Database errors pass through unchanged.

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
