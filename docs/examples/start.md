## Open a temporary ledger

Run the setup below first in a notebook, then return to the lesson. The `accounting` object records and reads entries in a temporary Swiss franc ledger.

<Flow :steps="[['SQLite', 'In memory', 'store'], ['Session', 'Active', 'book'], ['Ledger', 'CHF', 'cash']]" />

```python
from datetime import date
from uuid import uuid4
from ezstorages import Accounting, database, models
from sqlalchemy.ext.asyncio import AsyncSession

engine = database.create_engine("sqlite+aiosqlite:///:memory:")
async with engine.begin() as connection:
    await connection.run_sync(models.Base.metadata.create_all)

session = AsyncSession(engine)
await session.begin()
ledger_id = uuid4()
accounting = Accounting(session, ledger_id, actor="owner")
await accounting.create_ledger(currency="CHF")
```
