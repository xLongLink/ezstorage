# Host integration

The **host** is the application that calls EZstorages. It authorizes access, selects the [books](./books) and maps business events to [postings](./postings). EZstorages validates and records them.

<AccountingPrinciple kind="integration" />

## Own the transaction

Pass a SQLAlchemy or SQLModel `AsyncSession` to `ezstorages.asyncio.Accounting`. The host starts the transaction, commits or rolls it back, and closes the session. [Synchronous applications](./api#reopen-a-ledger) use `ezstorages.Accounting` with a `Session`.

Install `pip install "ezstorages[aiosqlite]"` before running either example. Both run independently in memory. The first records the [refundable deposit](./books#record-a-first-entry): EUR 75 received and EUR 75 owed.

```python
import asyncio
from datetime import date
from ezstorages import models
from ezstorages.asyncio import Accounting, database
from sqlalchemy.ext.asyncio import AsyncSession


async def main() -> None:
    engine = database.create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)

        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, actor="user:42")
            await accounting.initialize(currency="EUR")
            bank = await accounting.create_account(code="bank")
            deposits = await accounting.create_account(code="deposits")
            await accounting.transfer(
                debit=bank,
                credit=deposits,
                amount="75.00",
                date=date(2026, 1, 1),
                key="deposit:1",
                description="Refundable deposit",
            )
            balance = await accounting.balance(bank)
        print("Bank balance:", balance, "EUR")
    finally:
        await engine.dispose()


asyncio.run(main())
```

After commit, the script prints `Bank balance: 75.00 EUR`. In an application, create the schema, settings and accounts once. Concurrent tasks can share the engine but need separate sessions.

## Record business data atomically

To save an event and its journal entry together, use the same database and transaction. Here the event ID determines the journal key. The first attempt raises an error after posting; the second succeeds.

```python
import asyncio
from datetime import date
from ezstorages import models
from ezstorages.asyncio import Accounting, database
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
            await books.create_account(code="bank")
            await books.create_account(code="deposits")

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

Neither the failed event nor its journal survives. The accepted event and its journal commit together. Host event retries need their own duplicate handling: journal idempotency does not make the host table insert idempotent.

## LongLink Solutions

- **Session:** `context.database` is a request-scoped SQLModel `AsyncSession`. Use it only when it points to the authorized entity’s database.
- **Actor:** after authorization, use the signed-in user’s ID as the actor. `context.user` can be absent; authorize a service identity or reject the operation in that case.
- **Active transaction:** the SDK’s user lookup may already have started one. Join that transaction instead of calling `begin()` again. The host explicitly commits on success or rolls back on failure. Request cleanup closes the session; it does not commit.
- **Database boundary:** a local transaction cannot commit changes across independently provisioned databases. The host chooses the correct database before accounting begins.

## Schema and connection setup

The SDK uses `SQLModel.metadata` for its migrations and test schema. Include `ezstorages.models.Base.metadata` alongside it in Alembic’s `target_metadata`. Create both sets of tables in test setup. The host owns revisions and deployment; `create_all()` does not upgrade existing tables.

For SQLite, enable `PRAGMA foreign_keys=ON` on every connection before writes begin. The [library engine helper](./api#database-setup) configures this. A host engine must configure it too: SQLite cannot enable foreign keys after a write transaction starts, and accounting rejects writes in that state.

### Upgrade existing posting tables

New tables include `ck_bh_lines_foreign_amount`. A line must have either no source fields or both a three-letter uppercase currency and a nonzero integer `foreign_units` within the [posting limit](./amounts). Source and base amounts must have the same sign. The engine checks that the currency differs from the ledger currency.

For an existing `bh_lines` table, back up the database and validate historical rows before deployment. Add the check explicitly in a host Alembic revision; autogeneration may omit check constraints. Copy the check expression from `models.Line` into the revision. Use `op.create_check_constraint` on PostgreSQL or `op.batch_alter_table` on SQLite. Stop the migration if validation fails rather than rewriting posted entries. Test the upgrade on a copy and verify that the journal and trial balance are unchanged.

