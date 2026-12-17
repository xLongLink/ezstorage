---
title: "Application integration"
section: Application development
order: 5
guide:
  title: "Application development"
  description: "Save payments and ledger entries together in SQLite or PostgreSQL."
---

Pass your application’s database session to `Ledger` to save a payment and its ledger entry together.

## Set up the database

The `Payment` table stores who paid and how much. This example uses SQLite in memory.

```python
from uuid import UUID, uuid4
from decimal import Decimal
from ezstorages import sqlite
from ezstorages.sync import Ledger
from sqlmodel import Field, SQLModel, Session, create_engine


class Payment(SQLModel, table=True):
    id: UUID = Field(primary_key=True)
    customer: str
    amount: Decimal = Field(max_digits=19, decimal_places=2)


engine = create_engine("sqlite://")
sqlite.configure(engine)
SQLModel.metadata.create_all(engine)
```

## Record a payment

Sam leaves a €50 refundable deposit. The shop receives €50 in cash and owes Sam the same amount. Pass amounts in euros, whether you use `50`, `50.0`, or `Decimal("50.00")`.

```python
payment_id = uuid4()
payment = Payment(id=payment_id, customer="Sam", amount=Decimal("50.00"))

with Session(engine) as session, session.begin():
    session.add(payment)
    ledger = Ledger(session)
    deposits = ledger["deposits"]
    cash = ledger["cash"]
    ledger.record(deposits >> cash(payment.amount), id=payment_id)
```

## Find a payment

Use the shared ID to look up the customer and the accounts affected. Each stored posting reports its signed amount in cents, so €50 appears as 5,000.

```python
with Session(engine) as session, session.begin():
    payment = session.get(Payment, payment_id)
    entry = Ledger(session).entry(payment_id)

    print(payment.customer)  # Sam
    for line in entry.postings:
        print(line.account, line.amount)
    # cash 5000
    # deposits -5000
```
