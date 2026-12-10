# Known limitations

Blackhole is an initial implementation, not a completed production release.

- One functional currency per ledger, with a fixed scale from 0 to 9.
- No foreign exchange, tax subsystem, reconciliation, invoices, payroll, or ERP workflows.
- Individual postings are bounded to 9,000,000,000,000,000,000 minor units;
  report aggregates use unbounded integers.
- Account parentage, classification, codes, and ledger configuration cannot be
  changed through the supported API. Accounts may be activated or deactivated.
- Closing a fiscal period is irreversible through the API. Reversals and
  corrections require an open destination period and active posting accounts.
- Reports use the unclosed-nominal-account convention described in
  [accounting semantics](architecture.md). Manual nominal closing journals
  are not supported by this convention.
- A dimension filter selects individual lines, so filtered statements may not balance.
- Reports load ledger records into memory. There is no pagination, cache, or
  large-ledger performance guarantee.
- PostgreSQL operations serialize per ledger until the host transaction ends.
  Long host transactions therefore block other operations on that ledger.
- SQLite does not provide PostgreSQL row locks or equivalent concurrent report
  consistency. The host must enable foreign keys. Blackhole ensures an underlying
  SQLite transaction exists before its savepoints; report-only reads retain the
  host driver's isolation behavior. SQLite testing does not establish PostgreSQL
  concurrency guarantees.
- Database constraints cover keys, nonzero amounts, and ledger references;
  cross-row balancing, period rules, and immutability require controlled API use.
- Export is deterministic for unchanged data. It is not a signed archive,
  audit certification, database backup, or automatic import facility.
- LongLink compatibility was checked against SDK 0.11.1 during development,
  but no SDK compatibility test is currently retained in this repository.
- Reference comparisons currently cover one canonical business sequence at six
  historical cutoffs, not exhaustive behavioral equivalence or regulatory compliance.
- Python Accounting and GnuCash reference adapters are not implemented.
- Host-generated migrations have only been tested from an empty accounting
  schema. Upgrade fixtures for published schema versions do not yet exist.

Schema changes are deployed by consuming applications through their own
migration history. Blackhole never runs schema updates automatically.
