## Save and reopen a ledger

### SQLite

Keep a small business’s books in a local file so you can reopen them tomorrow.

<Flow :steps="[['Local app', 'SQLite', 'book'], ['Saved file', 'books.db', 'file']]" />

```python
from ezstorages import database

engine = database.create_engine("sqlite+aiosqlite:///./books.db")
```

`create_engine()` enables foreign keys. Keep transactions short because SQLite allows one writer at a time.

### PostgreSQL

For a shared database, use this connection **instead of SQLite**. Replace the example credentials with your server details.

<Flow :steps="[['Many writers', 'Shared app', 'book'], ['Server', 'PostgreSQL', 'store']]" />

```python
from ezstorages import database

engine = database.create_engine("postgresql+asyncpg://user:password@localhost/books")
```

Writes to the same ledger run one at a time.

### Create the tables

Before recording your first deposit, create the tables that hold accounts and transactions.

<Flow :steps="[['New database', 'Empty', 'store'], ['Tables', 'Ready', 'book']]" />

```python
from ezstorages import models

async with engine.begin() as connection:
    await connection.run_sync(models.Base.metadata.create_all)
```

`create_all()` creates missing tables. For existing tables, apply migrations using `models.Base.metadata`.

### Save the first account

Create a ledger once. Save its printed ID so you can find the same books tomorrow. The session commits the new account on success and rolls back on error.

<Flow :steps="[['New ledger', 'CHF', 'book'], ['Account', 'Bank', 'bank'], ['Success', 'Commit', 'check']]" />

```python
from uuid import uuid4
from ezstorages import Accounting
from sqlalchemy.ext.asyncio import AsyncSession

ledger_id = uuid4()
async with AsyncSession(engine) as session, session.begin():
    accounting = Accounting(session, ledger_id, actor="owner")
    await accounting.create_ledger(currency="CHF")
    await accounting.create_account(code="bank", name="Bank", kind="cash")
print(ledger_id)
```

### Reopen the books

Use the same database and ledger ID in a new session. Check access before opening a user’s ledger.

<Flow :steps="[['Saved ID', 'Ledger', 'book'], ['Chart', 'Bank', 'bank']]" />

```python
async with AsyncSession(engine) as session, session.begin():
    accounting = Accounting(session, ledger_id, actor="owner")
    for account in await accounting.chart():
        print(account.name)  # Bank
await engine.dispose()
```

Use a separate session for each concurrent task.

If a query is cancelled, let the transaction roll back. Retry it with the same journal keys and actor.
