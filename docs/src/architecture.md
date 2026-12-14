# Architecture

Standalone `Ledger` manages its database connections and commits each successful call. The [embedded APIs](./integration) use the application's transaction. The async API runs the same operations through `AsyncSession.run_sync()`.

## Database design

Each database holds one ledger. Balances are calculated from postings.

```mermaid
erDiagram
    accounting_entries ||--|{ accounting_postings : contains
    accounting_entries {
        uuid id PK
        date date
        string description
        datetime recorded_at
        uuid reversal_of FK,UK
    }
    accounting_postings {
        uuid entry_id PK,FK
        int position PK
        string account
        bigint units
    }
    accounting_closed_periods {
        date start PK
        date end
        datetime recorded_at
    }
```

The primary key (PK) identifies a row. A foreign key (FK) references another row. The unique key (UK) on `reversal_of` permits one direct reversal per entry.

| Model | Storage |
| --- | --- |
| `models.Entry` | `id` is the event UUID. `date` determines the accounting period. `recorded_at` is the UTC write time. |
| `models.Posting` | `position` preserves line order. `amount` maps to the signed `units` column. |
| `models.ClosedPeriod` | `start` and `end` are inclusive. |

Use `Ledger` for writes. Direct inserts bypass balance and period checks.

## Transaction lifecycle

The engine validates the postings and coordinates writers so a period cannot close between the date check and insertion.

1. Look up the event UUID. Return an identical entry or reject a [conflicting retry](./integration#retry-a-payment).
2. For a new event, check that the accounting date is open.
3. Write the entry and postings within a **savepoint**, a rollback point inside the application's transaction.

In embedded mode, the application commits or rolls back. A returned entry remains readable after rollback, even though its database row no longer exists.
