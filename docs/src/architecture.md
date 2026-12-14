# How the engine works

The [standalone sale](./start#run-a-standalone-project) uses one call to `transfer()`. To understand what the host can rely on, follow that sale from an input request to the rows visible after commit.

## Package structure

`src/ezstorages/__init__.py` exports `Accounting`, `schemas` and `models`. Applications call the [public API](./api) rather than invoking services directly. The services assume that the caller has already established the required transaction and locks.

| Module under `src/ezstorages/` | Responsibility |
| --- | --- |
| `engine.py` | Binds `Accounting` to a session, checks transaction state, coordinates writes and builds report date filters. |
| `asyncio.py` | Runs the same operations through `AsyncSession.run_sync()` so both APIs apply the same rules. |
| `types.py` | Defines account code, text and signed integer limits. |
| `schemas/posting.py`, `schemas/journal.py` | Validate individual account movements and the ordered request using Pydantic. |
| `schemas/balance.py` | Describes a calculated account total. Balances have no table. |
| `services/journals.py` | Builds transfers and reversals, checks totals and retries, saves entries and reads history. |
| `services/periods.py` | Checks posting dates and records or lists closed ranges. |
| `services/balances.py` | Calculates account movement and trial balances from postings. |
| `services/records.py` | Detaches returned records from the session and restores UTC on timestamps read without a time zone. |
| `models/entry.py`, `models/posting.py`, `models/period.py` | Map SQLModel objects to the three tables below. |

An input **schema** defines what a caller can submit. A **model** describes a stored row. For example, `schemas.Posting(account="cash", amount=1200)` supplies the business facts. The engine adds the entry ID and position when it creates `models.Posting`. The `amount` field maps directly to the `units` column, which stores `1200`.

## Database design

One database represents one set of books. There is no ledger identifier on each row, so account prefixes cannot isolate independent books. The host selects the database before opening a session. Stable account codes let the host reuse its own account directory without copying customer or building records into the engine.

```mermaid
erDiagram
    entries ||--|{ postings : contains
    entries {
        uuid id PK
        string key UK
        date date
        string description
        datetime recorded_at
        uuid reversal_of FK,UK
    }
    postings {
        uuid entry_id PK,FK
        int position PK
        string account
        bigint units
    }
    closed_periods {
        date start PK
        date end
        datetime recorded_at
    }
```

A **primary key** (PK) identifies a row. A **foreign key** (FK) references another row. A **unique key** (UK) prevents duplicate values.

- `entries.date` determines the accounting period. `recorded_at` captures when the engine wrote the record in UTC. `key` identifies the host request. A reversal points to the original `entries.id` through `reversal_of`; uniqueness permits at most one direct reversal.
- `postings.entry_id` and `position` form a composite primary key. Positions start at zero, preserving order even if an account occurs twice. The database checks nonnegative positions, trimmed account codes of 1–255 characters and nonzero [integer units](./amounts) within range.
- `closed_periods` stores an inclusive date range and the time it was closed. The database requires `start <= end`. The service checks for overlaps and compares new entry dates with these ranges.

For `sale:42`, let `S` represent the generated entry UUID. The engine writes one entry and these two postings:

| entry_id | position | account | units (cents) |
| --- | ---: | --- | ---: |
| S | 0 | cash | 1200 |
| S | 1 | service-income | −1200 |

The zero total is a rule across rows. Direct table inserts bypass the engine's balance and period checks. Use `post()` or `transfer()` for new entries and [reverse mistakes](./history#reverse-without-erasing) so reports retain the original evidence.

## Transaction lifecycle

`transfer()` builds two signed postings and calls `post()`. A [compound entry](./postings#a-journal-can-have-more-than-two-sides) enters the same path with a journal supplied by the host.

```mermaid
flowchart TD
    A["Validate request and check zero total"] --> B["Serialize writes in the host transaction"]
    B --> C{"Key already used?"}
    C -->|Yes| D{"Same request?"}
    D -->|Yes| E["Return original entry"]
    D -->|No| F["Reject request"]
    C -->|No| G{"Date open?"}
    G -->|No| F
    G -->|Yes| H["Flush entry and ordered postings"]
    H --> I["Return detached entry"]
    E --> J["Host commits or rolls back"]
    I --> J
```

1. Pydantic rejects zero amounts when validating each posting. Before reserving a writer, `post()` checks that the amounts sum to zero. Integer arithmetic makes the comparison exact.
2. The engine requires an active transaction. SQLite reserves its writer before the checks. PostgreSQL takes a `SHARE ROW EXCLUSIVE` lock on `closed_periods` inside the operation's savepoint. This prevents another accounting writer from closing a period between the date check and insertion.
3. The engine checks the key **before** the date. An identical retry can therefore recover a January entry after January closes. Changing the ordered postings, date, description or reversal target conflicts with the original request.
4. For a new key and open date, the engine **flushes** the rows: it sends them to the database without committing. It detaches the result so the host can read the entry and its postings after the session closes.
5. A **savepoint** lets the database undo the accounting operation within the outer transaction. Releasing it does not commit the sale. If the host rolls back, the returned object can still exist in memory even though the database contains no sale.

See [transaction recovery](./history#errors-and-transaction-ownership) for how to handle failures.
