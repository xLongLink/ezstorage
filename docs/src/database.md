# Database setup

## SQLite

To keep entries between runs, use a file instead of memory:

```python
from ezstorages import database

engine = database.create_engine("sqlite+aiosqlite:///./accounting.db")
```

Save the [ledger ID](./ledger#chart-of-accounts). Reuse it to open the same books next time.

::: details SQLite connection settings
`create_engine()` enables foreign keys, sets a 30-second busy timeout and
starts transactions with `BEGIN IMMEDIATE`. Keep transactions short:
only one writer can use the database at a time.

If you create your own engine, enable `PRAGMA foreign_keys=ON` on every
connection before starting a transaction.
:::

## PostgreSQL

For multiple writers, use a PostgreSQL connection URL:

```python
engine = database.create_engine("postgresql+asyncpg://user:password@localhost/books")
```

Writes to the same ledger run one at a time.

## Create the tables

Run once for a new database:

```python
from ezstorages import models

async with engine.begin() as connection:
    await connection.run_sync(models.Base.metadata.create_all)
```

`create_all()` creates missing tables. It doesn’t upgrade existing ones.

::: details Migrations
Use `models.Base.metadata` as the target schema. Review and apply migrations
yourself. EZstorages never changes existing tables automatically.
:::

## Session ownership

Check access before opening a ledger. With an idle async session:

```python
from ezstorages import Accounting

async with session.begin():
    accounting = Accounting(session, authorized_ledger_id, actor="user:42")
    balances = await accounting.trial_balance()
```

The transaction commits on success and rolls back on error.
Use a separate session for each concurrent task.

::: details Interrupted writes
If a query is cancelled, let the error leave the transaction block.
Retry the entire transaction with the same journal keys and actor.
:::
