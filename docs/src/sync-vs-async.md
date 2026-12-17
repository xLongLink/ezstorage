---
title: "Sync vs Async"
section: Application development
order: 6
---

## Sync

With a synchronous session, Python waits for the database to return the balance before continuing.

```python
from sqlmodel import Session
from ezstorages.sync import Ledger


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

After the €50 deposit in [Application integration](/ezstorage/integration#record-a-payment), both versions return `Decimal("50.00")`.
