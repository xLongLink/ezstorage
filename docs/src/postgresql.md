# PostgreSQL

Use PostgreSQL for books shared across processes. Examples require Python 3.12+, an empty database and permission to create tables. Existing applications should use migrations instead of `create_all()`.

Set `DATABASE_URL` in the host environment with your connection details:

| Driver | URL format |
| --- | --- |
| [Psycopg](#synchronous) | `postgresql+psycopg://user:password@localhost/books` |
| [asyncpg](#asynchronous) | `postgresql+asyncpg://user:password@localhost/books` |

## Synchronous

```sh
python -m pip install ezstorages "psycopg[binary]>=3,<4"
```

Create the engine and tables before recording the [first entry](./walkthrough#record-a-first-entry).

```python
import os
import ezstorages
from sqlmodel import SQLModel, create_engine

engine = create_engine(os.environ["DATABASE_URL"])
SQLModel.metadata.create_all(engine)
```

Importing `ezstorages` registers its tables with SQLModel. Share the engine across requests and open a separate session for each request.

## Asynchronous

```sh
python -m pip install "ezstorages[asyncpg]"
```

```python
import os
import asyncio
from sqlmodel import SQLModel
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

async def main() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine) as session, session.begin():
            books = Accounting(session)
            print(await books.balance("bank"))
    finally:
        await engine.dispose()

asyncio.run(main())
```

Bank reads `0` for empty books or `7500` cents after only the [deposit](./books#record-a-first-entry). Use one session per concurrent task.

## Transaction isolation

Use the default `READ COMMITTED` for writes. A `SHARE ROW EXCLUSIVE` lock on `closed_periods` serializes postings, reversals and closes until the host transaction ends. Keep transactions short. Reports can still read committed entries.
