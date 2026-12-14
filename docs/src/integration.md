# Host integration

The **host** is the application that calls EZstorages. It authorizes access, selects the [books](./books) and maps business events to [postings](./postings). EZstorages validates and records them.

```mermaid
flowchart LR
    payment("Payment<br/>Host event") --> postings("Postings<br/>Host mapping")
    postings --> entry("Journal entry<br/>EZstorages"):::output
```

## Own the transaction

Pass a SQLAlchemy or SQLModel `AsyncSession` to `ezstorages.asyncio.Accounting`. The host starts the transaction, commits or rolls it back, and closes the session. [Synchronous applications](./api#reopen-a-ledger) use `ezstorages.Accounting` with a `Session`.

Install `pip install "ezstorages[aiosqlite]"` before running either example. Both run independently in memory. The first records the [refundable deposit](./books#record-a-first-entry): EUR 75 received and EUR 75 owed.

```python
import asyncio
from datetime import date
from sqlmodel import SQLModel
from ezstorages.asyncio import Accounting, database
from sqlalchemy.ext.asyncio import AsyncSession


async def main() -> None:
    engine = database.create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)

        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session)
            await accounting.transfer(
                debit="bank",
                credit="deposits",
                amount="75.00",
                date=date(2026, 1, 1),
                key="deposit:1",
                description="Refundable deposit",
            )
            balance = await accounting.balance("bank")
        print("Bank balance:", balance, "EUR")
    finally:
        await engine.dispose()


asyncio.run(main())
```

After commit, the script prints `Bank balance: 75.00 EUR`. Create the schema once. Concurrent tasks can share the engine but need separate sessions.

## Record business data atomically

To save an event and its journal entry together, use the same database and transaction. Here the event ID determines the journal key. The first attempt raises an error after posting; the second succeeds.

```python
import asyncio
from datetime import date
from sqlmodel import SQLModel
from ezstorages.asyncio import Accounting, database
from sqlalchemy import Column, String, Table, select
from sqlalchemy.ext.asyncio import AsyncSession


async def main() -> None:
    events = Table(
        "host_events",
        SQLModel.metadata,
        Column("id", String, primary_key=True),
    )
    engine = database.create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)

        async def record(event_id: str, *, fail: bool = False) -> None:
            async with AsyncSession(engine) as session, session.begin():
                await session.execute(events.insert().values(id=event_id))
                books = Accounting(session)
                await books.transfer(
                    debit="bank",
                    credit="deposits",
                    amount="75.00",
                    date=date(2026, 1, 1),
                    key=f"receipt:{event_id}",
                    description="Refundable deposit",
                )
                if fail:
                    raise RuntimeError("Host operation failed")

        try:
            await record("failed", fail=True)
        except RuntimeError:
            print("Host transaction rolled back")
        await record("accepted")

        async with AsyncSession(engine) as session, session.begin():
            books = Accounting(session)
            event_ids = await session.scalars(select(events.c.id))
            print(*event_ids)
            print(len(await books.journal()))
    finally:
        await engine.dispose()


asyncio.run(main())
```

Neither the failed event nor its journal survives. The accepted event and its journal commit together. Host event retries need their own duplicate handling: journal idempotency does not make the host table insert idempotent.

## LongLink Solutions

- **Session:** `context.database` is a request-scoped SQLModel `AsyncSession`. Use it only when it points to the authorized entity’s database.
- **Active transaction:** the SDK’s user lookup may already have started one. Join that transaction instead of calling `begin()` again. The host explicitly commits on success or rolls back on failure. Request cleanup closes the session; it does not commit.
- **Database boundary:** a local transaction cannot commit changes across independently provisioned databases. The host chooses the correct database before accounting begins.

## Schema and connection setup

Importing `ezstorages` registers `entries`, `lines` and `closed_periods` in the same `SQLModel.metadata` as the SDK. Import all host models before creating tables. The host controls schema creation. Use a fresh database for this schema: `create_all()` does not change existing columns or transfer entries.

For SQLite, enable `PRAGMA foreign_keys=ON` on every connection before starting a transaction. The [library engine helpers](./api#database-setup) configure this automatically. If the host supplies its own engine, accounting rejects writes with foreign keys disabled or without an outer database transaction.

A line must have either no source fields or both a three-letter uppercase currency and a nonzero integer `foreign_units` within the [posting limit](./amounts). Source and base amounts must have the same sign. The host checks that the source currency differs from the base currency.

