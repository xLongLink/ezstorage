# Host application integration

Blackhole supplies models and accounting services. The host application owns:

- Database configuration, connections, and session lifecycle.
- Migration generation, revision history, review, and deployment.
- Authentication, authorization, and trusted actor references.
- Transaction boundaries and decisions to commit or roll back.

Blackhole does not create tables, run migrations, or commit transactions.
Alembic is a development dependency here, not a Blackhole runtime requirement.

## Model registration and migrations

For an existing SQLAlchemy application, include both metadata objects in the
host's Alembic `env.py`, alongside the host's existing model imports:

```python
from blackhole import models
from myapp.database import Base

target_metadata = [Base.metadata, models.Base.metadata]
```

Alternatively, copy accounting table definitions into the host metadata before
model discovery. Use one approach, not both:

```python
from blackhole import models
from myapp.database import Base

models.register(Base.metadata)
target_metadata = Base.metadata
```

For LongLink Solutions, register with `SQLModel.metadata` in a Solution model
module loaded by the SDK's existing model discovery:

```python
from blackhole import models
from sqlmodel import SQLModel

models.register(SQLModel.metadata)
```

Generate and apply revisions with the host project's migration tooling. In a
LongLink Solution, use its existing `uv run longlink migrate` workflow.
Blackhole has no migration directory to add to Alembic `version_locations`,
no separate version table, and no migration command.

On a Blackhole upgrade, pin the intended package version, generate a new
host-owned revision, review the SQL and data changes, and test against a copy
of the existing database before deployment. Autogeneration is not a substitute
for reviewing data migrations or backend-specific constraints.
Do not use `metadata.create_all()` to upgrade an existing database.

The migration tests generate real Alembic revisions inside a temporary host
project, apply them, post accounting data, and downgrade and reapply them.
They also verify that a pre-existing host table and its data survive the cycle.

## Sessions and transactions

Pass the host's `AsyncSession` directly. A SQLModel asynchronous session works
because it subclasses SQLAlchemy's asynchronous session.

```python
from blackhole import Accounting

async with session.begin():
    accounting = Accounting(
        session,
        ledger_id,
        actor=actor_reference,
        grants=authorized_ledger_ids,
    )
    await accounting.post(journal)
```

In LongLink, the session is `ctx.database`. The Solution must derive the actor
and grants from trusted identity and authorization state. Do not accept grants
from request payloads.

Begin the unit of work before business queries or changes. SQLAlchemy queries
can implicitly begin a transaction; if one is already active, join that unit
of work instead of calling `begin()` again.

Blackhole uses operation-local savepoints. It never commits or rolls back
the host's outer transaction. A later business failure can therefore roll
back the accounting entry with the associated business changes.
See [transaction guarantees](architecture.md) for savepoint and locking details.
