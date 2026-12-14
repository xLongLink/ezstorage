# Installation and quickstart

EZstorages is a Python library for recording double-entry transactions in your application’s database. In **double-entry accounting**, every transaction has equal debits and credits. A payment can therefore increase cash and increase the amount owed to a customer at the same time.

The **host** is the application that calls the library. It decides what the payment means and which database holds the records.

| Decision | Host application | EZstorages |
| --- | --- | --- |
| Who can record a payment? | Authorizes the user and selects one set of books. | Uses the supplied database session. |
| What does the payment change? | Chooses accounts, currency and integer unit. | Checks that signed amounts balance. |
| What if delivery repeats? | Assigns a stable event key and handles duplicate business records. | Returns the original entry for an identical request. |
| When is the payment final? | Commits or rolls back the transaction. | Writes the entry and its account movements together. |

## Installation

Use Python 3.12 or later. For the standalone example, install EZstorages with Python’s built-in SQLite driver:

```sh
python -m pip install ezstorages
```

For other drivers and async sessions, see [SQLite](./sqlite) or [PostgreSQL](./postgresql).

## Run a standalone project

On 1 March 2026 a shop receives EUR 12 for a completed service. Assume no taxes or fees. The shop gains 1,200 cents in cash and earns 1,200 cents in revenue. EZstorages uses positive debits and negative credits, so the two account movements are `+1200` and `−1200`.

Save [the SQLite connection settings](./sqlite#connection-settings) as `sqlite_setup.py` and the following script as `sale.py` in the same directory. Run `python sale.py`. This example starts with an empty in-memory database on every run.

```python
from datetime import date
from ezstorages import Accounting
from sqlmodel import SQLModel, Session, create_engine
from sqlite_setup import configure_sqlite


engine = create_engine("sqlite:///:memory:")
configure_sqlite(engine)
SQLModel.metadata.create_all(engine)

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.transfer(
        debit="cash",
        credit="service-income",
        amount=1_200,
        date=date(2026, 3, 1),
        key="sale:42",
        description="Repair service",
    )

with Session(engine) as session, session.begin():
    books = Accounting(session)
    print(books.balance("cash"), books.balance("service-income"))

engine.dispose()
```

The second session prints `1200 -1200`. It can read the sale because the first transaction committed when its block ended. The negative revenue balance represents a credit, not a loss.

## Choose the next step

- To keep records between runs, choose [SQLite](./sqlite#synchronous) or [PostgreSQL](./postgresql#synchronous) and follow [Books and accounts](./books).
- To understand the stored rows and retry rules, [trace a posting](./architecture).
- For method signatures, return values and errors, see the [Python API](./api).
