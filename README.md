# Blackhole

An embeddable Python double-entry accounting engine. Distribution:
`blackhole-accounting`; imports: `blackhole`.

## What it does

- Independent ledgers, flat classified accounts with an active flag, and exact money.
- Caller-owned asynchronous SQLAlchemy sessions and transactions.
- Idempotent single-currency posting and linked reversals.
- Typed `journal()`, `balance()`, and `trial_balance()` reports with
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
    await accounting.create_ledger(schemas.LedgerConfig(id=ledger_id, name="Company", currency="USD"))
    cash = await accounting.create_account(schemas.AccountConfig(code="1000", name="Cash", kind=schemas.AccountType.ASSET))
    capital = await accounting.create_account(schemas.AccountConfig(code="3000", name="Capital", kind=schemas.AccountType.EQUITY))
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
The host must enforce any closed-date or backdating policy.

Register `blackhole.models.Base.metadata` with your migration tooling, or use
`blackhole.models.register(host_metadata)` before model discovery.
Your project generates, reviews, stores, and applies its own migrations.
Blackhole ships no migration revisions and never changes the schema at runtime.

### Breaking schema changes

The minimal schema removes the period table, ledger `scope`, entry `period_id`
and `corrects_id`, account `parent_id` / `postable`, and line dimensions and
references. Journal references and `reverses_id` remain. Hosts must generate and
review migrations, preserve existing records and any needed historical metadata,
and review foreign-key dependency order before dropping columns or tables.
There is no automated database reset.

Removing dimensions, correction links, and line references changes idempotency
fingerprints, even when those fields were empty. Hosts must review existing
idempotency records and retry handling; old fingerprints are not automatically
compatible with new requests. Correct posted entries with a reversal and a
replacement journal.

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

PostgreSQL tests require Docker or a disposable database.
See [contributing](CONTRIBUTING.md). License: [Apache-2.0](LICENSE).
