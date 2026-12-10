# Blackhole

An embeddable Python double-entry accounting engine. Distribution:
`blackhole-accounting`; imports: `blackhole`.

## What it does

- Independent ledgers, hierarchical accounts, and exact single-currency posting.
- Caller-owned asynchronous SQLAlchemy sessions and transactions.
- Idempotency, linked reversals, corrections, periods, and posting dimensions.
- Typed journal, general ledger, trial balance, financial statements, and exports.

This is an initial implementation, not a claim of production readiness.
See [validation](docs/validation.md) and [limitations](docs/limitations.md).

## Getting started

Requires Python 3.12+. PostgreSQL is the production target; SQLite is for local
development. The package is prepared for distribution but has not been published.

```sh
uv sync --locked
uv run python examples/standalone.py
```

```python
from datetime import date
from uuid import uuid4
from blackhole import Accounting, schemas

ledger_id = uuid4()
async with session.begin():  # session is provided by your application
    accounting = Accounting(session, ledger_id, actor="user:42", grants=frozenset({ledger_id}))
    await accounting.create_ledger(
        schemas.LedgerConfig(id=ledger_id, name="Company", scope="organization:1", currency="USD")
    )
    await accounting.create_period(
        schemas.PeriodConfig(name="2026", fiscal_year="2026", start=date(2026, 1, 1), end=date(2026, 12, 31))
    )
    cash = await accounting.create_account(
        schemas.AccountConfig(code="1000", name="Cash", kind=schemas.AccountType.ASSET)
    )
    capital = await accounting.create_account(
        schemas.AccountConfig(code="3000", name="Capital", kind=schemas.AccountType.EQUITY)
    )
    entry = await accounting.post(
        schemas.Journal(
            date=date(2026, 1, 1),
            key="capital:1",
            description="Initial capital",
            postings=(
                schemas.Posting(account_id=cash.id, amount="1000.00"),
                schemas.Posting(account_id=capital.id, amount="-1000.00"),
            ),
        )
    )
```

Positive amounts are debits; negative amounts are credits. Supply trusted grants
from your application's authorization layer. Blackhole does not authenticate users.

Register `blackhole.models.Base.metadata` with your migration tooling, or use
`blackhole.models.register(host_metadata)` before model discovery.
Your project generates, reviews, stores, and applies its own migrations.
Blackhole ships no migration revisions and never changes the schema at runtime.
See [integration](docs/integration.md), [accounting semantics](docs/architecture.md),
and [upstream references](docs/references.md).

## Operations

```sh
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run pytest -m 'not postgres and not differential and not compatibility'
uv run pytest -m differential
uv run pytest -m postgres
uv sync --locked --group compatibility
uv run pytest -m compatibility
uv build
```

Reference and PostgreSQL tests fail if explicitly selected without prerequisites.
See [contributing](CONTRIBUTING.md). License: [Apache-2.0](LICENSE).
