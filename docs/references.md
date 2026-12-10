# Upstream research

Research started 2026-12-10. No upstream accounting implementation code is
copied into Blackhole. GPL engines are test-only independent executables or
development dependencies; they are not imported by the distributed package.
Licenses below describe upstream projects, not a legal compatibility opinion.

| Project | License | Evidence and design implications |
| --- | --- | --- |
| [Python Accounting](https://github.com/ekmungai/python-accounting) | MIT | README describes SQLAlchemy entities, currencies, reporting periods, explicit posting, reversals, reports, and hash chains. Its documented concurrent hash-chain race and SQLite floating-point limitations argue against hashes as an integrity boundary and against SQLite NUMERIC storage. No custom session, event-driven period creation, invoice hierarchy, or global configuration is adopted. |
| [Beancount](https://github.com/beancount/beancount) | GPL-2.0 | `beancount/ops/balance.py` reconstructs balances from transactions, includes descendants, and permits inferred tolerances. `parser/booking.py` separates booking from validation. Blackhole reconstructs balances but requires exact zero imbalance; no inferred amounts, inventories, or tolerance. Balance assertions and dated scenarios inform differential testing. |
| [Beanquery](https://github.com/beancount/beanquery) | GPL-2.0 | README describes SQL-like queries over tabular ledger data. Useful as an external reporting tool; not needed for six fixed typed reports. |
| [hledger](https://github.com/hledgerorg/hledger) | GPL-3.0 | `hledger-lib/Hledger/Data/Transaction.hs` models transactions as balanced postings and implements reversal by sign negation. Embedded tests include compound, implicit, and multi-commodity postings. It documents display/entry precision tolerances; Blackhole intentionally rejects all nonzero residuals. CLI reports provide an independent oracle for explicit single-currency scenarios. |
| [Ledger](https://github.com/ledger/ledger) | BSD-3-Clause | README describes stateless journal-derived reports; regression fixtures include balance assertions, posting dates, and parent accounts. Adopt reproducible journal-derived reports, not virtual postings or implicit balancing. |
| [GnuCash](https://github.com/Gnucash/gnucash) | GPL (see upstream LICENSE) | `libgnucash/engine/Transaction.h` defines transactions and splits with zero-sum values in the transaction currency. Its edit/commit/rollback lifecycle and repair of imbalances serve an interactive application; Blackhole only persists validated entries. Python bindings require system libraries and are not yet a reference adapter. |
| [Apache OFBiz](https://github.com/apache/ofbiz-framework) | Apache-2.0 | Framework README documents separate business applications in `apache/ofbiz-applications`, entity/service infrastructure, and integration tests. This ERP/service-container architecture is outside core scope. Accounting entity research must follow the applications repository, not the old framework path. |
| [Apache Fineract](https://github.com/apache/fineract) | Apache-2.0 | `fineract-provider/.../JournalEntryWritePlatformServiceImpl.java` checks debit/credit totals using BigDecimal, disabled accounts, closure dates, and linked reversals in a transaction. Adopt these checks, not Spring, product-specific accounting processors, or timestamp-derived IDs. Blackhole uses UUIDs and allows correction in a later open period. |
| [TigerBeetle](https://github.com/tigerbeetle/tigerbeetle) | Apache-2.0 | `docs/coding/financial-accounting.md` explains five account classes, normal signs, and linked multi-debit/credit operations. Adopt explicit signs and integer accounting units; do not require its separate server. |
| [pgledger](https://github.com/pgr0ss/pgledger) | MIT | README and SQL interface document caller-transaction composability, finite positive amounts, payload-sensitive idempotency, ordered batches, and READ COMMITTED retries. Adopt composability and strict idempotency. Reconstruct accounting-date balances rather than trusting recorded running balances when backdated postings exist. |

## LongLink

Inspected `sdk/pyproject.toml`, `sdk/longlink/context.py`,
`sdk/longlink/database/base.py`, and `sdk/longlink/app.py` at main commit
`6965bcd0bc2ea4cdab17c300100c63b95cdf40be`.
The SDK requires Python >=3.12, SQLAlchemy 2.x, SQLModel, Pydantic 2.x,
Alembic and asynchronous sessions. `Context` exposes `ctx.database` and
`ctx.user`. `Database.session()` does **not** commit automatically.
Its test database uses `SQLModel.metadata`.

Blackhole uses SQLAlchemy directly: SQLModel's asynchronous session subclasses
SQLAlchemy's session. Models can be copied into host metadata before migration
discovery. LongLink is not a runtime dependency. Compatibility is pinned to
0.11.1 for execution, separately from main-branch research.

## Decisions

- Single functional currency; scale belongs to an immutable ledger.
- Signed BIGINT minor units avoid SQLite NUMERIC float conversion. Public
  amounts remain Decimal. No exchange-rate fields until semantics are defined.
- Every write locks its ledger before validating; PostgreSQL READ COMMITTED
  provides a simple per-ledger serialization boundary. This favors correctness
  over throughput. No balance cache or mutable running balances.
- Same-ledger composite foreign keys prevent accidental tenant mixing.
- Periods are explicit, non-overlapping, inclusive date ranges. Closing is
  irreversible through the API. No automatic year-end journals.
- Corrections append entries linked to the original. Exact reversals are
  separately identified, with at most one direct reversal per entry.
- Host-provided grants control ledger access. They are not authentication;
  the host must derive them from trusted authorization state.

## Reuse inventory

Runtime: SQLAlchemy (MIT), Pydantic (MIT), Python standard library.
Optional: asyncpg (Apache-2.0), aiosqlite (MIT), Alembic (MIT).
No vendored code. The Apache-2.0 license text is a standard license document.
External test adapters implement original format translation, not copied
upstream calculation algorithms.

## Research limits

This is an initial source review, not a comprehensive upstream audit.
OFBiz accounting entities, Fineract integration scenarios, GnuCash report
bindings, and Python Accounting differential execution need deeper evaluation.
Do not treat listing a project here as independent validation.
