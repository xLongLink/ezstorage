# Databases

Use `create_all()` for a new database. For existing applications, use [migrations](#migrations).

## SQLite

EZstorages enables foreign keys on the first accounting write if SQLite has not yet started a transaction. The [Quickstart](./start) needs no extra setup.

If your application writes first, call `sqlite.configure(engine)` before the first connection. SQLite cannot enable foreign keys inside a transaction. The examples below configure every connection using the default driver settings.

### Synchronous SQLite

The [base installation](./start#installation) includes SQLite support. Use `sqlite://` for temporary storage or a file URL to keep entries between runs.

```python
from ezstorages import sqlite
from sqlmodel import SQLModel, create_engine

engine = create_engine("sqlite:///./books.db")
sqlite.configure(engine)
SQLModel.metadata.create_all(engine)
```

### Asynchronous SQLite

```sh
pip install "ezstorages[aiosqlite]"
```

```python
from ezstorages import sqlite
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine("sqlite+aiosqlite:///./books.db")
sqlite.configure(engine)
```

SQLite allows one writer. On `SQLITE_BUSY`, roll back and retry the entire transaction with the [same event IDs](./api#retry-the-same-event).

## PostgreSQL

Set `DATABASE_URL` to your database URL. Use `postgresql+psycopg://` for synchronous access or `postgresql+asyncpg://` for async access.

### Synchronous PostgreSQL

```sh
pip install ezstorages "psycopg[binary]>=3,<4"
```

```python
import os
import ezstorages
from sqlmodel import SQLModel, create_engine

engine = create_engine(os.environ["DATABASE_URL"])
SQLModel.metadata.create_all(engine)
```

### Asynchronous PostgreSQL

```sh
pip install "ezstorages[asyncpg]"
```

```python
import os
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(os.environ["DATABASE_URL"])
```

Use `READ COMMITTED` for writes. PostgreSQL locks `accounting_closed_periods` until the transaction ends, so keep write transactions short.

## Async sessions

Append this to either async setup. An empty ledger returns `0`.

```python
import asyncio
from ezstorages.asyncio import Accounting
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import AsyncSession

async def main():
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    async with AsyncSession(engine) as session, session.begin():
        books = Accounting(session)
        print(await books.balance("bank"))
    await engine.dispose()

asyncio.run(main())
```

## Migrations

Import `ezstorages` alongside your models in Alembic’s `env.py` to register the [accounting tables](./architecture#database-design):

```python
import ezstorages
from sqlmodel import SQLModel

target_metadata = SQLModel.metadata
```

If your application uses a separate SQLAlchemy metadata object, pass both objects as a list to Alembic. Include each table only once. Generated revisions that reference `sqlmodel.sql.sqltypes` also need `import sqlmodel`.

### Upgrade an existing ledger

Back up the database and stop writers. Confirm the old tables belong to EZstorages. If the ledger already uses event UUIDs, rename the tables in a host Alembic revision:

```python
from alembic import op

def upgrade() -> None:
    op.rename_table("entries", "accounting_entries")
    op.rename_table("postings", "accounting_postings")
    op.rename_table("closed_periods", "accounting_closed_periods")

    op.drop_index("ix_entries_date", table_name="accounting_entries")
    op.create_index("ix_accounting_entries_date", "accounting_entries", ["date"])
    op.drop_index("ix_postings_account", table_name="accounting_postings")
    op.create_index("ix_accounting_postings_account", "accounting_postings", ["account"])
```

The example assumes the default SQLModel index names. Check them against your database. Use SQLite 3.26 or later with [foreign keys enabled](#sqlite) or PostgreSQL. Update raw SQL and application foreign key declarations to use the new names.

Use explicit renames instead of accepting generated drop-and-create operations. `create_all()` would create empty tables alongside your existing books.

If `entries.key` exists, first save each old key and its `entries.id` in your application. Reuse those UUIDs when retrying historical events. Preserve posting references and reversal links. Remove the key's unique constraint and column in a separate migration before renaming the tables.

If your application previously passed decimal amounts, convert requests and retries to [minor units](./amounts). Do not rescale stored `units`.

Compare entry counts, balances and closed periods with the backup. Check a known reversal and any [application references](./extensions). Retry one existing event with its original UUID and details. Its entry count and balances must stay unchanged.
