# Databases

## SQLite

EZstorages enables foreign keys on the first accounting write if SQLite has not yet started a transaction.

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

SQLite allows one writer. On `SQLITE_BUSY`, roll back and retry the entire transaction with the [same event IDs](./integration#retry-a-payment).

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
from ezstorages.asyncio import Ledger
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import AsyncSession

async def main():
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        print(await ledger.balance("bank"))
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
