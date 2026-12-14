# PostgreSQL

Use PostgreSQL when several application processes need access to the same books. Create an empty database for the examples and give the application role permission to create tables there. For an existing project, use the host's migrations instead of running `create_all()`.

Use Python 3.12 or later. Set `DATABASE_URL` in the host environment using the URL format for your driver. Replace the example credentials, host and database name with your own.

## Synchronous

Install Psycopg and EZstorages:

```sh
python -m pip install ezstorages "psycopg[binary]>=3,<4"
```

Use `postgresql+psycopg://user:password@localhost/books` as the URL format. Save this as `ledger.py` to run the [accounting lessons](./books#record-a-first-entry) against PostgreSQL.

```python
import os
from contextlib import contextmanager
from ezstorages import Accounting
from sqlmodel import SQLModel, Session, create_engine


engine = create_engine(os.environ["DATABASE_URL"])
SQLModel.metadata.create_all(engine)


@contextmanager
def open_books():
    with Session(engine) as session, session.begin():
        yield Accounting(session)
```

The host helper `open_books()` opens one session per transaction. Exiting normally commits the changes. An exception leaving the block rolls them back. Reuse the engine across requests and dispose of it when the application shuts down.

## Asynchronous

Install the asyncpg driver:

```sh
python -m pip install "ezstorages[asyncpg]"
```

Use `postgresql+asyncpg://user:password@localhost/books` as the URL format. Run this script to check the bank balance without recording a transaction.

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

The script prints `0` for empty books or `7500` cents if the only entry is the [refundable deposit](./books#record-a-first-entry). Concurrent tasks can share the engine but need separate sessions.

## Transaction isolation

Use PostgreSQL's default `READ COMMITTED` isolation for writes. EZstorages locks `closed_periods` in `SHARE ROW EXCLUSIVE` mode until the host transaction ends. This serializes postings, reversals and period closes while allowing reports to read committed entries. Keep the transaction short so other writers can proceed.
