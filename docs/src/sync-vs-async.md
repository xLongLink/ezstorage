# Sync vs Async

Choose the ledger that matches your application’s database session. Both examples read the same cash balance using a [database engine](./databases) connected to an existing ledger.

## Sync

With a synchronous session, Python waits for the database to return the balance before continuing.

```python
from ezstorages.sync import Ledger
from sqlmodel import Session


def cash_balance(engine):
    with Session(engine) as session, session.begin():
        ledger = Ledger(session)
        return ledger.balance("cash")
```

## Async

With an asynchronous session, `await` lets Python run other tasks while the database responds.

```python
from ezstorages.asyncio import Ledger
from sqlalchemy.ext.asyncio import AsyncSession


async def cash_balance(engine):
    async with AsyncSession(engine) as session, session.begin():
        ledger = Ledger(session)
        return await ledger.balance("cash")
```

After the €50 deposit in [Application integration](./integration#record-a-payment), both versions return `Decimal("50.00")`.
