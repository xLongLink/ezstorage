# Quickstart

## Installation

Use Python 3.12 or later. Python includes the SQLite driver.

```sh
pip install ezstorages
```

## Simple Usage

Record a EUR 12 cash sale in a temporary SQLite database. Pass the amount in cents.

```python
from uuid import uuid4
from datetime import date
from ezstorages import Accounting, sqlite
from sqlmodel import SQLModel, Session, create_engine

engine = create_engine("sqlite://")
sqlite.configure(engine)
SQLModel.metadata.create_all(engine)

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.transfer(
        debit="cash",
        credit="service-income",
        amount=1_200,
        date=date.today(),
        id=uuid4(),
        description="Repair service",
    )
    print(books.balance("cash"))  # 1200
```
