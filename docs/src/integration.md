<SectionIntro>

# Host integration

Save business records and journal entries together in a transaction your application controls.

</SectionIntro>

A **host** is the application that calls EZstorages. It defines the accounting entity, authorizes operations, selects a database and maps business events to postings. The engine validates and records those postings; it does not interpret an order, lease or project milestone.

<Flow :steps="[['Host event', 'Payment', 'bill'], ['Host mapping', 'Postings', 'file'], ['Engine', 'Journal', 'book']]" />

Read [books and accounts](./books) for the storage boundary and [balanced postings](./postings) for the journal format.

## Own the transaction

Use `ezstorage.asyncio.Accounting(session, actor=...)` with a SQLAlchemy or SQLModel `AsyncSession`. The host starts the transaction and commits or rolls it back. EZstorages does not close the session.

A **session** tracks database work. A **transaction** groups changes that must succeed or fail together. If a business record and its journal share a database, save both in the same transaction. For a synchronous host, bind `ezstorage.Accounting` to its SQLAlchemy `Session` instead.

The complete example below is an async host, not a second required setup for the learning path. It uses memory, so it does not touch `books.db`. Its receipt means the same thing as the [first-entry example](./api#synchronous-script): EUR 75 cash received against EUR 75 owed back.

<CodeExample>

<<< @/../examples/deposit.py

<template #console>

```text
Bank balance: 75.00 EUR
```

</template>
</CodeExample>

The host creates the schema and initializes the books once. Inside `session.begin()`, it binds the actor and posts the entry. A successful exit commits; an escaping exception rolls back. The balance is printed only after commit.

For normal requests, reuse the configured engine and initialized database. Do not create tables, initialize settings or recreate accounts on each request. Concurrent tasks can share an engine but need separate sessions.

## Record business data atomically

This example adds a host-owned event table. It shows where business persistence belongs without requiring a restaurant, company or project model. The event ID determines the journal key.

<CodeExample>

```python
import asyncio
from datetime import date
from ezstorage import models
from ezstorage.asyncio import Accounting, database
from sqlalchemy import Column, MetaData, String, Table, select
from sqlalchemy.ext.asyncio import AsyncSession


async def main() -> None:
    host_metadata = MetaData()
    events = Table(
        "host_events",
        host_metadata,
        Column("id", String, primary_key=True),
    )
    engine = database.create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(host_metadata.create_all)
            await connection.run_sync(models.Base.metadata.create_all)

        async with AsyncSession(engine) as session, session.begin():
            books = Accounting(session, actor="service:payments")
            await books.initialize(currency="EUR")
            await books.create_account(code="bank", kind="cash")
            await books.create_account(code="deposits", kind="liability")

        async def record(event_id: str, *, fail: bool = False) -> None:
            async with AsyncSession(engine) as session, session.begin():
                await session.execute(events.insert().values(id=event_id))
                books = Accounting(session, actor="service:payments")
                accounts = {account.code: account for account in await books.chart()}
                await books.transfer(
                    debit=accounts["bank"],
                    credit=accounts["deposits"],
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
            books = Accounting(session, actor="service:payments")
            event_ids = await session.scalars(select(events.c.id))
            print(*event_ids)
            print(len(await books.journal()))
    finally:
        await engine.dispose()


asyncio.run(main())
```

<template #console>

```text
Host transaction rolled back
accepted
1
```

</template>
</CodeExample>

Neither the failed event nor its journal survives. The accepted event and its journal commit together. Host event retries need their own duplicate handling: journal idempotency does not make the host table insert idempotent.

## LongLink Solutions

The same ownership rules apply to LongLink:

- **Session:** `context.database` is a request-scoped SQLModel `AsyncSession`. Use it only when it points to the authorized entity’s database.
- **Actor:** after authorization, use the signed-in user’s ID as the actor. `context.user` can be absent; authorize a service identity or reject the operation in that case.
- **Active transaction:** the SDK’s user lookup may already have started one. Join that transaction instead of calling `begin()` again. The host explicitly commits on success or rolls back on failure. Request cleanup closes the session; it does not commit.
- **Database boundary:** a local transaction cannot commit changes across independently provisioned databases. The host chooses the correct database before accounting begins.

## Schema and connection setup

The SDK uses `SQLModel.metadata` for its migrations and test schema. Include `ezstorage.models.Base.metadata` alongside it in Alembic’s `target_metadata`. Create both sets of tables in test setup. The host owns revisions and deployment; `create_all()` does not upgrade existing tables.

For SQLite, enable `PRAGMA foreign_keys=ON` on every connection before writes begin. The [library engine helper](./api#database-setup) configures this. A host engine must configure it too: SQLite cannot enable foreign keys after a write transaction starts, and accounting rejects writes in that state.

PostgreSQL uses the same session API. The core locks the settings row to serialize accounting operations. See [database setup](./api#database-setup) for connection URLs.

