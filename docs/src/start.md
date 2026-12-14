# Installation and quickstart

EZstorages records transactions in your Python application’s database. In **double-entry accounting**, each transaction’s debits equal its credits.

| Host (your application) | EZstorages |
| --- | --- |
| Authorizes access and selects the books | Uses the supplied session |
| Chooses accounts, currency and unit | Checks that debits equal credits |
| Assigns event UUIDs and prevents duplicate business records | Returns the original entry on identical retries |
| Commits or rolls back | Writes each entry and its account movements together |

## Installation

Python 3.12+ with built-in SQLite:

```sh
python -m pip install ezstorages
```

## Run a standalone project

On 1 March 2026, a shop earns EUR 12 in cash for a repair, with no taxes or fees. EZstorages uses signed cents here:

```mermaid
flowchart LR
    sale("EUR 12 × 100 cents/EUR") --> cash("Cash<br/>Debit +1200"):::output
    sale --> income("Service income<br/>Credit −1200"):::output
```

Save `sale.py` beside [`sqlite_setup.py`](./sqlite#connection-settings). Run `python sale.py` for a fresh in-memory database.

```python
from uuid import uuid4
from datetime import date
from ezstorages import Accounting
from sqlmodel import SQLModel, Session, create_engine
from sqlite_setup import configure_sqlite

engine = create_engine("sqlite:///:memory:")
configure_sqlite(engine)
SQLModel.metadata.create_all(engine)
sale_id = uuid4()

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.transfer(
        debit="cash",
        credit="service-income",
        amount=1_200,
        date=date(2026, 3, 1),
        id=sale_id,
        description="Repair service",
    )

with Session(engine) as session, session.begin():
    books = Accounting(session)
    print(books.balance("cash"), books.balance("service-income"))

engine.dispose()
```

Generate `sale_id` once per sale. In an application, reuse the stored sale UUID for [retries](./api#retry-the-same-event).

The second session prints `1200 -1200` because the first committed. Negative revenue here means a credit, not a loss.

## Choose the next step

Keep records between runs: [SQLite](./sqlite) or [PostgreSQL](./postgresql) → [Python walkthrough](./walkthrough)

[Trace a posting](./architecture) · [Python API](./api)
