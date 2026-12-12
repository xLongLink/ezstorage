# EZstorages

EZstorages is an asynchronous double-entry accounting library for Python 3.12+.
A [LongLink Solution](https://longlink.dev) can give each building, project, or
company an independent ledger. The same library works outside LongLink.

## Design

- DO keep common operations easy to read at the call site.
- DO use typed inputs, immutable results, and actionable errors.
- DO share one posting path for simple transfers and compound journals.
- DO keep calculation, persistence, and terminal rendering independent.
- DON'T build abstractions for hypothetical extensions.
- DON'T put industry workflows or a LongLink dependency in the engine.

## Integration

- DO support SQLite/aiosqlite and PostgreSQL/asyncpg equally.
- DO accept host-owned SQLAlchemy and SQLModel async sessions.
- DO leave authorization and ledger selection to the Solution.
- DO let the host own transactions, schema creation, and Alembic revisions.
- DO check [the SDK](https://github.com/xLongLink/longlink/tree/main/sdk) or `../longlink/sdk` before changing integration contracts.
- DON'T commit, close, or roll back a caller's outer transaction.

## Accounting

- DO scope every operation to one authorized ledger.
- DO preserve source currencies and exact base amounts.
- DO require nonzero postings that sum to zero in minor units.
- DO check identical retries before enforcing closed-period locks.
- DO preserve the actor, original postings, and reversal links.
- DON'T accept floats or silently round posting inputs.
- DON'T edit posted history to correct a mistake.

## Feature development

- DO state the accounting rule and work through an independent example first.
- DO compare relevant open-source implementations and tests before adding major features.
- DO implement the simplest suitable behavior independently and respect source licenses.
- DO test invariants, edge cases, concurrency, retries, rollback, and ledger isolation where relevant.
- DO review the result for duplicated rules, unnecessary dependencies, and extra public API.

Use [Beancount](https://github.com/beancount/beancount) and
[hledger](https://github.com/simonmichael/hledger) for ledger and reporting
ideas, [GnuCash](https://github.com/Gnucash/gnucash) for reconciliation,
[ERPNext](https://github.com/frappe/erpnext) and
[Odoo](https://github.com/odoo/odoo) for fiscal periods and tax,
[Frappe Books](https://github.com/frappe/books) and
[Django Ledger](https://github.com/arrobalytics/django-ledger) for workflows,
and [TigerBeetle](https://github.com/tigerbeetle/tigerbeetle) for transaction guarantees.

## Presentation and documentation

- DO keep Rich optional and support plain terminals.
- DO show expected results alongside runnable Python examples.
- DO explain each new concept in `docs/src` with a practical example, a formula, and a diagram where useful.
- DON'T print implicitly or require console dependencies to use reports.
- DON'T document proposed behavior as available.

## Verification

Run `uv sync --locked`, `uv run ruff format --check .`, `uv run ruff check .`,
`uv run ty check`, `uv run python -m pytest`, and `uv build`. Set `DATABASE_URL`
to a disposable PostgreSQL database for the full suite. Run `npm ci` and
`npm run build` from `docs/` for VitePress changes.
