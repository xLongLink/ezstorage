# Validation

The current suite executed on 2026-12-10 passed 32 tests on Python 3.12.13, including:

- SQLite accounting scenarios, API rejection paths, and deterministic exports.
- Beancount 3.2.0 and hledger 1.42.1 comparisons at six accounting-date cutoffs.
- Generated transaction sequences using Hypothesis and an exact-money property.
- PostgreSQL 17.7 tests through Testcontainers.
- Real host-generated Alembic migration cycles on PostgreSQL and SQLite.
- Reproduced and corrected legacy SQLite savepoint commits after host failure.
- Aggregate reports and reversals beyond individual posting bounds under low
  Decimal context precision.

The initial pre-refactor baseline passed 26 tests. The SQLite regression failed
before the transaction guard and passed afterward.
CI is configured for Python 3.12–3.14; configuration alone does not establish
successful execution on each version or on GitHub-hosted runners.
Subsequent changes must be rerun before extending these claims.
SDK compatibility is not checked by the current suite.

## Validation matrix

| Capability | Evidence | Limits |
| --- | --- | --- |
| Double-entry, compound entries, opening capital | Canonical scenario, independent Decimal calculator, external balance comparisons | Explicit single-currency amounts only |
| Historical balances | Six differential cutoffs; general-ledger opening and closing assertions | Accounting dates, not recorded-time historical snapshots |
| Trial balance and statements | Independent balances normalized to five account classifications; canonical expected statements | External native statement formatting and closing conventions are not compared |
| Reversals and corrections | Canonical sequence plus API linkage, later-period reversal, and retry tests | No automatic replacement workflow or period reopening |
| Ledger isolation and grants | API rejection tests and PostgreSQL composite-FK tests | Trusted host grants; no database row-level authorization |
| Period locking | API rejection and concurrent PostgreSQL close/post tests | No privileged override |
| Idempotency | Retry/conflict tests, generated sequences, eight concurrent PostgreSQL retries | Ledger-scoped keys; actor is part of payload identity |
| Atomicity | Host business/accounting rollback and recovery after constraint failure | Caller must own and finish the outer transaction |
| Dimensions | Project allocation and exact-match reporting assertions | Not compared with external engine tagging conventions |
| Monetary precision | Boundary tests, explicit half-even rounding, Hypothesis round trips under low Decimal precision | Posting never rounds |
| Migrations | Host-generated revisions, schema comparison, downgrade/reapply, and retained business rows | Only the initial schema; historical upgrades need fixtures when schema versions change |
| Data portability | Typed export round trip and repeated-byte equality | No import adapter or cryptographic verification |
| LongLink | Historical SDK 0.11.1 execution during development | No retained SDK compatibility test |

## Independent inputs

`tests/scenarios/business.json` is the common source for every engine. It includes
hand-calculated year-end balances and statement totals. Blackhole, Beancount,
and hledger each receive inputs translated directly from that source.
The independent Decimal calculator imports no production models or calculations.

Beancount and hledger adapters normalize debit-positive signs, account names,
currency, and inclusive dates. Financial statement comparisons aggregate
independent external balances under Blackhole's documented classifications.
This is evidence for arithmetic, not a claim that native report semantics
or regulatory requirements are identical.

Reference inputs and hledger CSV output remain in pytest temporary directories.
Use `--basetemp=artifacts/pytest --junitxml=artifacts/results.xml` to retain
reproducible failure artifacts. CI uploads these artifacts even on failure.

Missing hledger, a version mismatch, or missing Beancount fails the selected
differential suite. PostgreSQL tests require either Docker or `DATABASE_URL`;
they do not silently substitute SQLite.
