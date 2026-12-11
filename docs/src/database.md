# Database and migrations

## PostgreSQL

PostgreSQL is the only supported backend. The package includes asyncpg.
Use a SQLAlchemy asynchronous URL:

```text
postgresql+asyncpg://user:password@localhost/ezstorage
```

ezstorage uses ledger-scoped queries, composite foreign keys, and
ledger-row locks for write serialization. These do not replace application-level
authorization.

## Host-managed migrations

In your Alembic `env.py`:

```python
from ezstorage import models

target_metadata = models.Base.metadata
```

If the host has its own tables, Alembic also accepts a sequence:

```python
target_metadata = [HostBase.metadata, models.Base.metadata]
```

`HostBase` is your application's declarative base. Table keys across metadata
objects must be unique.

Generate, review, store, and apply migration revisions in the host project.
ezstorage ships no migration revisions and never changes the schema at runtime.
This initial implementation targets fresh schemas; it provides no legacy-schema
upgrade path. The existing `bh_` table names remain unchanged by the package rename.

## Session ownership

```python
from ezstorage import Accounting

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
- Store currency metadata and use a single two-decimal currency per ledger.
- Store account display names and external references.
- Enforce closed dates, backdating rules, and correction policies.
- Apply migrations and operate database backups.
