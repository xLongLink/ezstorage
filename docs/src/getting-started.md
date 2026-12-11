# Getting started

## Install

Requires Python 3.12+ and PostgreSQL. The asyncpg driver is included.
Until a PyPI release is available, install from the repository:

```sh
pip install "ezstorage @ git+https://github.com/xLongLink/ezstorage.git"
```

For a local development checkout:

```sh
git clone https://github.com/xLongLink/ezstorage.git
cd ezstorage
uv sync --locked
```

## Create the schema

Use `ezstorage.models.Base.metadata` in your application's Alembic configuration.
Generate, review, and apply a migration before running the example.
See [database and migrations](./database.md).

ezstorage never creates or upgrades tables at runtime.

## Post your first journal

Set `DATABASE_URL` to your application's database, for example
`postgresql+asyncpg://user:password@localhost/ezstorage`.
Run this after applying your migration:

```python
import os
import asyncio
from uuid import uuid4
from datetime import date
from ezstorage import Accounting, schemas
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine


async def main() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    try:
        ledger_id = uuid4()
        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, ledger_id, actor="user:42")
            await accounting.create_ledger()
            cash = await accounting.create_account(schemas.AccountConfig(code="1000"))
            capital = await accounting.create_account(schemas.AccountConfig(code="3000"))
            entry = await accounting.post(
                schemas.Journal(
                    date=date(2026, 1, 1),
                    key="capital:1",
                    description="Initial capital",
                    postings=(
                        schemas.Posting(account_id=cash.id, amount="1000.00"),
                        schemas.Posting(account_id=capital.id, amount="-1000.00"),
                    ),
                )
            )
            balances = await accounting.trial_balance(schemas.ReportFilter(end=date(2026, 1, 31)))
            print(entry.id)
            for balance in balances:
                print(balance.account.code, balance.net)
    finally:
        await engine.dispose()


asyncio.run(main())
```

The cash account has a net of `1000.00`; capital has `-1000.00`.
The outer transaction commits when its context exits successfully.

## Integrate with your application

Authorize the caller's access to a ledger **before** constructing `Accounting`.
Supply a stable actor identity and reuse the ledger's UUID for subsequent work.
The example creates a fresh ledger each time it runs.

Your application owns the session and outer transaction. Each write uses a
savepoint; ezstorage does not commit the outer transaction.
