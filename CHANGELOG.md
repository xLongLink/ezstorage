# Changelog

## 0.1.0 — Unreleased

- Initial asynchronous single-currency accounting implementation.
- Host-owned sessions, transactions, metadata registration, and migrations.
- Explicit period locking, linked corrections and reversals, analytical dimensions,
  typed reports, and deterministic exports.
- Independent Beancount/hledger comparisons, property tests, and PostgreSQL tests.
- Separate persistence, posting services, and database-independent report calculations.
- Corrected SQLite legacy-driver savepoints so a later host rollback undoes accounting writes.

The unused SQLite lock counter was removed from `bh_ledgers` during development.
Hosts that created the earlier development schema must generate their own
migration to drop `version`; no published schema compatibility is claimed.

The initial release is still under development. See the validation matrix and
known limitations before embedding it in a production application.
