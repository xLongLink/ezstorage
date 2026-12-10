# Accounting model and transaction contract

Blackhole stores ledgers, immutable account structure, explicit fiscal periods,
posted journal headers, and ordered posting lines. There are no persisted
drafts. An application can keep its own drafts.

The public boundary uses frozen Pydantic models. Persistence is internal.
Tables use the `bh_` prefix. UUIDs identify records; account codes are unique
within a ledger. Accounts form a tree with same-class, non-postable parents.
Parents and classifications cannot be changed through the public API.
Activation affects future posting, not historical reporting.

Migration revisions belong entirely to the host project. Blackhole exposes
metadata for the host's migration discovery and ships no revision history.
Schema upgrades are reviewed and deployed through the host's existing workflow.

## Code boundaries

`engine.py` is the public orchestration boundary. `database.py` owns scoped
database access and savepoints. `services/catalog.py` and `services/posting.py`
hold mutation rules and never finish the host transaction.

`reporting.py` calculates reports from an immutable loaded snapshot, without
database calls. Each report loads the ledger once; nested statement calculations
reuse that snapshot. Aggregation stays in integer minor units until result
serialization, avoiding repeated Decimal conversions and context-dependent sums.
Snapshots are operation-local, not caches.

Amounts enter as Decimal, strings, or integers, never floats or booleans.
Posting rejects fractional minor units instead of silently rounding.
Explicit rounding uses ROUND_HALF_EVEN. Scale is 0–9; each posting's absolute
minor-unit value is at most 9,000,000,000,000,000,000. Aggregate calculations
use unbounded Python integers and convert to Decimal without global-context
dependence.

## Unit of work

The caller supplies an AsyncSession and owns its transaction. Blackhole never
commits or rolls back that outer transaction. Each write uses a SAVEPOINT,
so its own database changes roll back on failure. SQLAlchemy flushes existing
caller-pending changes before creating a SAVEPOINT; callers must handle failures
in those changes at their own unit-of-work boundary.

PostgreSQL writes and reports lock the ledger row until the outer transaction
ends. All engine writes use the same lock order. Use READ COMMITTED. Retry
serialization/deadlock failures by retrying the complete host transaction,
never just a fragment. When touching multiple ledgers, acquire them in UUID
order or handle database deadlock retries. Do not share one AsyncSession across
concurrent tasks.

SQLite requires foreign keys enabled by the host. Before creating a savepoint,
Blackhole starts the underlying SQLite transaction if the driver has not done so.
This prevents legacy sqlite3 mode from committing a released outermost savepoint.
It serializes writers database-wide. It is not evidence of
PostgreSQL concurrency correctness.

## Journal and reports

Entries contain at least two nonzero postings with exact zero signed sum.
Positive means debit; negative means credit. General journal order is accounting
date, recording time, entry UUID, then line number.

Opening balances are ordinary balanced entries, normally against equity.
Report dates are inclusive. Trial balance reports debit-minus-credit movement
in its selected range; omitting the start date includes all history.
General ledger exposes opening balance, movements, and closing balance.
Balance sheet uses all entries through its end date. Income statement uses
only revenue and expense activity within its range.

Assets and expenses have debit-positive normal balances. Liabilities, equity
and revenue have credit-positive normal balances. Balance sheet adds all
unclosed revenue less expenses to equity as cumulative unclosed earnings.
It separately shows prior earnings and current results relative to an explicit
fiscal start date. Fiscal closing locks dates; it does not reset nominal
accounts or move retained earnings. Manual nominal closing journals are not
currently supported by the report convention.

Dimensions are application-defined string key/value pairs on individual lines.
Entry dimensions supply defaults; line dimensions override the same key.
Filtering is AND across exact key/value matches. Split an allocation into
separate posting lines; there are no implicit percentages or duplicated amounts.
A filtered trial balance need not balance, and a filtered balance sheet need
not satisfy the accounting identity when only one side was tagged.
Hierarchy balances include descendants exactly once; never sum rolled-up rows
to compute a trial balance.

## Integrity boundary

The API checks balancing, account status, hierarchy, period coverage, dimensions,
grants, reversal relationships, and idempotency payloads. The database enforces
unique keys, nonzero bounded integer lines, valid date ranges and same-ledger
references. Cross-row balancing and append-only behavior require controlled API
access in this initial schema; raw SQL can bypass them.

Host authentication and grants are trusted inputs. A malicious database
administrator, compromised host process, or direct table writer is outside the
API threat boundary. Do not grant arbitrary table writes to untrusted callers.
No hash chain, audit certification, legal compliance, or tamper-proof storage
is claimed. Backups and access controls belong to the host.
