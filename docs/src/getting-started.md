# Getting started

## Install

Requires Python 3.12+. Until a PyPI release is available, install from the repository:

```sh
pip install "ezstorage @ git+https://github.com/xLongLink/ezstorage.git"
```

For a local development checkout:

```sh
git clone https://github.com/xLongLink/ezstorage.git
cd ezstorage
uv sync --locked
```

## Configure a database

Choose [SQLite or PostgreSQL](./database.md) and set `DATABASE_URL` to its
SQLAlchemy asynchronous URL:

```sh
export DATABASE_URL='sqlite+aiosqlite:///./accounting.db'
```

The example explicitly creates tables in a fresh database. For an application,
use `ezstorage.models.Base.metadata` in Alembic and apply reviewed migrations
instead. ezstorage never creates or upgrades tables on its own.

## Post your first journal

This example creates a fresh CHF ledger, deposits capital, and prints its trial
balance. Save it as `first_journal.py`, then run `python first_journal.py`.

```python
import asyncio
import os
from datetime import date
from uuid import uuid4
from ezstorage import Accounting, models
from ezstorage.database import create_engine
from sqlalchemy.ext.asyncio import AsyncSession


async def main() -> None:
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)
        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, uuid4(), actor="user:42")
            await accounting.create_ledger(currency="CHF")
            bank = await accounting.create_account(code="1000", name="Bank", kind="cash")
            capital = await accounting.create_account(code="3000", name="Capital", kind="equity")
            entry = await accounting.transfer(
                date=date(2026, 1, 1), key="capital:1", description="Initial capital", debit=bank, credit=capital, amount="1000.00"
            )
            print(entry.key)
            for balance in await accounting.trial_balance():
                print(balance.account.code, balance.net)
    finally:
        await engine.dispose()


asyncio.run(main())
```

Expected output:

```text
capital:1
1000 1000.00
3000 -1000.00
```

Bank has a debit of `1000.00`; capital has a credit of `1000.00`. Together they
sum to zero. The outer transaction commits when its context exits successfully.
See [accounting basics](./guide.md) for why both accounts increase economically.

## Reuse the ledger

Persist the ledger UUID in your application. For subsequent operations, construct
`Accounting` with that same UUID; do not call `create_ledger()` again.

Authorize the caller's access **before** constructing `Accounting`. Supply a
stable actor identity. The example creates a new ledger each time it runs, so its
key does not demonstrate a retry across runs.

Your application owns the session and transaction. Each write uses a savepoint;
ezstorage does not commit the outer transaction. See [LongLink SDK integration](./database.md#longlink-sdk-integration)
to reuse a Solution's session rather than creating a second engine.
