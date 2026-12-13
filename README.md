# EZstorages

Record payments and track balances in Python. Each database holds one set
of books for a company or independently accounted project.

[Documentation](https://xlonglink.github.io/ezstorage/)

## Getting started

Requires Python 3.12+.

```sh
python -m pip install "ezstorages>=0.1.1"
```

[Accounting fundamentals](https://xlonglink.github.io/ezstorage/assets.html#accounting-fundamentals) ·
[API](https://xlonglink.github.io/ezstorage/api.html)

## Using EZstorages

For a [synchronous script](docs/src/api.md#synchronous-script), use
`from ezstorage import Accounting, run`. Pass a regular function to
`run(url, operation, actor="owner")` and call methods without `await`.

For an [async session](docs/src/api.md#async-application), use `from ezstorage.asyncio import Accounting, database`.
Bind `Accounting(session, actor="owner")` to the authorized database.
Call `initialize(currency="CHF")` once per new database. Reopen the same
database to continue working with its accounts and entries.

Positive amounts are debits; negative amounts are credits.
Check user permissions before opening the database.
Use two-decimal currencies. Foreign postings retain the original amount and
currency; all entries balance in the ledger's base currency. See
[invoices](docs/examples/invoices.md#vat-and-sales-tax), [adjustments](docs/src/liabilities-and-equity.md#adjusting-entries),
[periods and corrections](docs/src/accounts.md#closing-periods), and [financial reports](docs/src/accounts.md#financial-statements).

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
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run python -m pytest
uv build
```

SQLite tests run locally. Set `DATABASE_URL` to a disposable PostgreSQL database
to run the full suite. License: [Apache-2.0](LICENSE).
