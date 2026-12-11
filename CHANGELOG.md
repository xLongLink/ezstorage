# Changelog

## Unreleased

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
`bh_accounts.active`, `bh_entries.reference`, and `bh_entries.fingerprint`.
Before migration, preserve needed reference data and decide whether formerly
disabled accounts may accept postings. No automatic upgrade is provided.

The `bh_ledgers.scale` column is also removed. Before dropping it, verify every
ledger uses scale 2. Other scales require reviewed conversion of stored line
units; dropping the column alone would reinterpret historical amounts.
Only currencies compatible with two-decimal accounting are supported.
