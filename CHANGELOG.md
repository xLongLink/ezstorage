# Changelog

## Unreleased

- Rename the project, Python package, and distribution to `ezstorage`.
- Add a VitePress documentation site published through GitHub Pages.
- Aggregate trial balances in PostgreSQL instead of loading individual postings;
  remove the reporting module and account-loading helper. Preserve zero-movement
  accounts, inclusive dates, ledger isolation, and exact totals beyond bigint.
- Return `tuple[Balance, ...]` from `trial_balance()`. Remove `TrialBalance` and
  its ledger-wide totals.
- Remove `LedgerConfig`; call `create_ledger()` without arguments. Hosts own
  currency metadata and must keep each ledger's postings in a single currency.
- Remove `AccountConfig.name` and `Account.name`. Hosts own account display names.
- Install asyncpg by default; remove the `postgres` extra.
- Fold posting and retry loading into `Accounting.post()` and inline the
  PostgreSQL migration test setup.
- Remove legacy timestamp normalization. Database reads remain timezone-aware;
  manually constructed `Entry.recorded_at` values keep their supplied timezone
  or lack of one.
- Support PostgreSQL only. Remove SQLite dependencies, locking workarounds, and
  tests. Run all database tests against disposable PostgreSQL schemas.
- Remove `Accounting.reverse()` and `Entry.reverses_id`. Corrections are ordinary
  balanced journals with no link or one-correction limit.
- Remove `Accounting(grants=...)` and `exceptions.AccessError`. Hosts must
  authorize ledger selection before constructing `Accounting`. Ledger-scoped
  queries and cross-ledger database constraints remain.
- Remove `ReportFilter.account_id`. Reports cover all accounts in the ledger.
- Reuse the loaded entry's actor when checking idempotent retries.
  Entry outputs now preserve actor whitespace, matching the stored identity.
- Remove account activation and `Accounting.set_account_active()`. All accounts
  are eligible for posting.
- Remove `Journal.reference` and `Entry.reference`. Hosts own external links.
- Compare stored entries directly for idempotent retries instead of storing hashes.
- Consolidate session ownership in `Accounting` and remove report snapshots.
- Move posting into `Accounting` and filter report dates in SQL.
- Remove `LedgerConfig.id`; ledger identity comes from `Accounting.ledger_id`.
- Fix monetary precision at two decimal places. Remove `LedgerConfig.scale` and
  the scale arguments from `money.units()` and `money.amount()`.
- Remove `TrialBalance.difference`; callers can subtract credit from debit.

Existing hosts must review and apply their own migrations to drop
`bh_ledgers.currency`, `bh_accounts.name`, `bh_accounts.active`,
`bh_entries.reference`, `bh_entries.fingerprint`, and
`bh_entries.reverses_id` with its foreign-key and unique constraints.
Archive any required reversal links before dropping them. Review host
authorization before removing grants from constructor calls. SQLite hosts must
migrate their data to PostgreSQL before upgrading.
Preserve currency and account-name metadata in host tables before dropping it.
Before migration, preserve needed reference data and decide whether formerly
disabled accounts may accept postings. No automatic upgrade is provided.

The `bh_ledgers.scale` column is also removed. Before dropping it, verify every
ledger uses scale 2. Other scales require reviewed conversion of stored line
units; dropping the column alone would reinterpret historical amounts.
Only currencies compatible with two-decimal accounting are supported.
