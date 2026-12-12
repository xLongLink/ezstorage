# Database and migrations

## Choose a backend

| Backend | Typical use | Async URL |
| --- | --- | --- |
| SQLite | Local examples and single-writer development | `sqlite+aiosqlite:///./accounting.db` |
| PostgreSQL | Shared services and concurrent writers | `postgresql+asyncpg://user:password@localhost/ezstorage` |

Both use the same accounting API and metadata. Do not use a development SQLite
file as a substitute for testing PostgreSQL concurrency.

## PostgreSQL

The package includes asyncpg.
Use a SQLAlchemy asynchronous URL:

```text
postgresql+asyncpg://user:password@localhost/ezstorage
```

EZstorages uses ledger-scoped queries, composite foreign keys, and
ledger-row locks for write serialization. These do not replace application-level
authorization.

## SQLite

SQLite uses the asynchronous `aiosqlite` driver. Use the supplied engine factory
to enable foreign keys and safe outer transactions:

```python
from ezstorages.database import create_engine

engine = create_engine("sqlite+aiosqlite:///./accounting.db")
```

The factory enables `PRAGMA foreign_keys=ON`, sets a 30-second busy timeout, and
starts transactions with `BEGIN IMMEDIATE`. It also accepts PostgreSQL URLs,
which are passed to SQLAlchemy without SQLite-specific configuration.

For a host-created SQLAlchemy or SQLModel engine, enable foreign keys on every
connection before writes or a physical transaction begins:

```python
from sqlalchemy import event


@event.listens_for(engine.sync_engine, "connect")
def enable_foreign_keys(connection, _record):
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
```

Register this listener during engine setup, before its first connection is
opened. `engine` is the host's asynchronous SQLite engine. If your driver starts
transactions immediately, run the pragma in autocommit mode during connection
setup.

EZstorages enables foreign keys and starts `BEGIN IMMEDIATE` when no physical
SQLite transaction exists yet. If the host already started a physical
transaction with foreign keys disabled, accounting rejects the operation;
SQLite cannot enable that pragma inside the transaction. Roll back, configure
the connection, and retry the complete host operation.

This explicit transaction handling also prevents legacy SQLite savepoints from
escaping the rollback guarantees of the outer SQLAlchemy transaction.

SQLite serializes writers at database level; it does not provide PostgreSQL's
ledger-row locks. Keep transactions short. A file-backed database persists across
runs; `sqlite+aiosqlite:///:memory:` is transient and tied to connection lifetime.

## Host-managed migrations

In your Alembic `env.py`:

```python
from ezstorages import models

target_metadata = models.Base.metadata
```

If the host has its own tables, Alembic also accepts a sequence:

```python
target_metadata = [HostBase.metadata, models.Base.metadata]
```

`HostBase` is your application's declarative base. Table keys across metadata
objects must be unique.

Generate, review, store, and apply migration revisions in the host project.
EZstorages ships no migration revisions and never changes the schema at runtime.
Review migrations when adopting new ledger or account fields; `create_all()`
does not upgrade existing tables. The existing `bh_` table names remain unchanged.

## Session ownership

```python
from ezstorages import Accounting

async with session.begin():
    accounting = Accounting(session, authorized_ledger_id, actor="user:42")
    # Perform accounting work here.
```

The host controls commit and rollback. Each write runs in a savepoint.
Do not share one `AsyncSession` across concurrent tasks.

Cancellation during a database query, including a ledger-lock wait, can
invalidate the connection. A savepoint cannot recover an invalidated connection.
Let `CancelledError` propagate out of `session.begin()`, or explicitly roll back
the entire host transaction before reusing the session. Earlier uncommitted host
and accounting writes are lost. Retry the complete host operation in a new
transaction, keeping journal keys and actor identities stable.

## Host responsibilities

- Authenticate the caller and authorize ledger access before creating `Accounting`.
- Choose one two-decimal currency per ledger.
- Maintain account metadata and external business references.
- Choose when to call `close_period()` and enforce additional backdating rules.
- Apply migrations and operate database backups.

## LongLink SDK integration

A LongLink Solution already has an asynchronous SQLAlchemy-compatible session.
Reuse `Context.database`; do not create a separate accounting database or engine
for each request.

The following helper assumes the host has already checked that the current user
may read `authorized_ledger_id`:

```python
from uuid import UUID
from fastapi import HTTPException
from longlink import Context
from ezstorages import Accounting, schemas


async def read_balances(
    ctx: Context, authorized_ledger_id: UUID
) -> tuple[schemas.Balance, ...]:
    if ctx.user is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    accounting = Accounting(
        ctx.database, authorized_ledger_id, actor=f"user:{ctx.user.id}"
    )
    return await accounting.trial_balance()
```

`authorized_ledger_id` is a host-resolved value, not an unchecked URL parameter.
An authenticated LongLink context has already queried the user through this
session, which starts a transaction. Do not blindly call `session.begin()` again.
For writes, the host handler must explicitly commit that transaction on success
and roll it back on failure; closing the context does not commit accounting
writes.

Keep Solution business changes and accounting entries in the same session and
outer transaction so they commit together. Derive retry keys from stable business
identifiers and the actor from the authenticated context.

Include both metadata collections in the Solution's Alembic configuration:

```python
from sqlmodel import SQLModel
from ezstorages import models

target_metadata = [SQLModel.metadata, models.Base.metadata]
```

Import the Solution's models before Alembic reads its metadata. EZstorages tables
use their own declarative base: LongLink's `SQLModel.metadata.create_all()` alone
does not create them. Apply accounting migrations in each environment, and
enable `PRAGMA foreign_keys=ON` per connection on the Solution's SQLite engine
before writes. Use the connection listener above in the host's engine setup.
EZstorages supplies a physical transaction when one has not started yet, but
cannot repair a transaction already running with foreign keys disabled.

See the [LongLink SDK documentation](https://www.longlink.dev/docs/sdk/) for
request context and Solution setup.
