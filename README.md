# EZstorages

An asynchronous double-entry accounting library for Python and LongLink
Solutions. Use an independent ledger for each building, company, or project.

[Documentation](https://xlonglink.github.io/ezstorage/)

## What it does

- Record transfers and compound journals with exact amounts and safe retries.
- Classify accounts, allocate costs, close periods, and reverse entries.
- Calculate tax, exchange amounts into the ledger currency, and schedule depreciation.
- Read the general ledger, trial balance, balance sheet, income and cash flow statements.
- Compare budgets with actuals and reconcile bank statement lines.
- Display journals, trial balances, and statements with the optional `console` extra.

This is an initial implementation, not a claim of production readiness.

## Getting started

Requires Python 3.12+. SQLite (`aiosqlite`) and PostgreSQL (`asyncpg`) drivers
are included. Version 0.1.0 introduces the accounting API and replaces the
storage handler from 0.0.x.

```sh
python -m pip install "ezstorages>=0.1.1"
```

Upgrading from 0.1.0? Change `from ezstorage` to `from ezstorages`.

```python
import asyncio
from datetime import date
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from ezstorages import Accounting, database, models, reports


async def main():
    engine = database.create_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)
        async with AsyncSession(engine) as session, session.begin():
            books = Accounting(session, uuid4(), actor="user:42")
            await books.create_ledger(currency="CHF")
            bank = await books.create_account(code="1000", name="Bank", kind="cash")
            capital = await books.create_account(code="3000", name="Capital", kind="equity")
            await books.transfer(
                date=date(2026, 1, 1), key="capital:1", description="Initial capital", debit=bank, credit=capital, amount="1000.00"
            )
            sheet = reports.balance_sheet(await books.trial_balance())
            print(sheet.total_assets, sheet.total_equity)  # 1000.00 1000.00
    finally:
        await engine.dispose()


asyncio.run(main())
```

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
