# EZstorages

EZstorages is a double-entry accounting library for Python 3.12+.
One database holds one set of books. A [LongLink Solution](https://longlink.dev)
or standalone host decides which company, restaurant, building or project
keeps those books.

## Design

- DO keep common operations easy to read at the call site.
- DO use typed inputs, immutable results, and actionable errors.
- DO share one posting path for simple transfers and compound journals.
- DO expose the synchronous API through `ezstorage` and host sessions through `ezstorage.asyncio`.
- DO keep calculation, persistence, and terminal rendering independent.
- DON'T build abstractions for hypothetical extensions.
- DON'T put industry workflows or a LongLink dependency in the engine.

## Integration

- DO support SQLite/aiosqlite and PostgreSQL/asyncpg equally.
- DO accept host-owned SQLAlchemy and SQLModel async sessions.
- DO leave authorization and database selection to the host.
- DO let the host choose the chart and map business events to postings.
- DON'T seed accounts, infer account kinds from codes or impose tax rules.
- DO let the host own transactions, schema creation, and Alembic revisions.
- DO check [the SDK](https://github.com/xLongLink/longlink/tree/main/sdk) or `../longlink/sdk` before changing integration contracts.
- DON'T commit, close, or roll back a caller's outer transaction.

## Accounting

- DO use a separate database for each independent set of books.
- DO enforce one settings row and database-wide account codes and retry keys.
- DO preserve report provenance when results leave the database.
- DON'T add organization or ledger selectors to the accounting API.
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
- DO test invariants, edge cases, concurrency, retries, rollback, and database isolation where relevant.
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

- DO isolate Rich imports in the console module and support plain terminals.
- DO organize documentation around generic engine concepts, not an industry chart or curriculum.
- DO use synchronous examples for standalone scripts and separate async examples for host-owned sessions.
- DO show relevant imports and expected results alongside runnable Python examples.
- DO state setup and execution order explicitly when examples share one database.
- DO explain each new concept in `docs/src` with a practical example, a formula, and a diagram where useful.
- DON'T print implicitly or require console dependencies to use reports.
- DON'T document proposed behavior as available.

### Teaching style

- DO use clear, precise academic language and a neutral instructional tone.
- DO define technical terms on first use and link to prerequisite lessons.
- DO build from familiar concepts to more advanced ones in logical steps.
- DO state the assumptions, units, time period, and meaning of each variable.
- DO develop one idea per paragraph and explain how it leads to the next.
- DO explain why a rule applies and how the inputs determine the result.
- DO work through the amounts before showing code and interpret the output.
- DON'T repeat the same explanation in the introduction, caption, and example.
- DO motivate definitions, formulas, and library mechanisms with a practical decision.
- DO vary the facts of a worked example when this helps readers apply the rule independently.
- DO distinguish accounting principles from EZstorages conventions and assumptions specific to an example.

## Verification

Run `uv sync --locked`, `uv run ruff format --check .`, `uv run ruff check .`,
`uv run ty check`, `uv run python -m pytest`, and `uv build`. Set `DATABASE_URL`
to a disposable PostgreSQL database for the full suite. Run `npm ci` and
`npm run build` from `docs/` for VitePress changes.
