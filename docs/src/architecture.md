# How the engine works

Use the [public API](./api). Internal services assume `Accounting` has checked the transaction and acquired the required locks. The async API runs the same operations through `AsyncSession.run_sync()`.

## Database design

The host selects one database per [ledger](./books) before opening a session. Rows have no ledger ID, so account prefixes cannot isolate books.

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

- `entries.date` sets the accounting period; `recorded_at` records the UTC write time. `key` identifies the request. Unique `reversal_of` permits one direct reversal per original entry.
- `postings` requires nonnegative positions, trimmed account codes of 1–255 characters and nonzero [integer units](./amounts) within range. Zero-based positions preserve order even for repeated accounts.
- `closed_periods` requires `start <= end` (inclusive). The engine rejects overlapping periods and new entries on closed dates.

For the [EUR 12 sale](./start#run-a-standalone-project), the input **schema** supplies `account` and `amount`. The stored **model** maps `amount` to `units` and adds the entry UUID (`S`) and position:

| entry_id | position | account | units (cents) |
| --- | ---: | --- | ---: |
| S | 0 | cash | 1200 |
| S | 1 | service-income | −1200 |

Balances come from postings, not a separate table. Direct inserts bypass the engine’s zero-total and period checks.

## Transaction lifecycle

`transfer()` sends two signed postings through `post()`, the same path as a [compound entry](./postings#a-journal-can-have-more-than-two-sides).

```mermaid
flowchart TD
    A["Validate nonzero amounts and zero total"] --> B["Serialize writes in the host transaction"]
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

[SQLite](./sqlite#concurrent-writes) reserves its writer. [PostgreSQL](./postgresql#transaction-isolation) locks `closed_periods` inside the write’s **savepoint**, a rollback point within the host transaction. Neither allows another writer to close the period between validation and insertion.

Checking the [retry key](./api#retry-the-same-event) first lets identical requests succeed after closing.

A **flush** sends rows to the database without committing. The detached result remains readable even if the [host rolls back](./api#errors-and-transaction-ownership) and the sale disappears.
