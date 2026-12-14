# Application integration

Pass your application’s database session to `Ledger` to save a payment and its ledger entry together.

## Set up the database

The `Payment` table stores who paid and how much. This example uses SQLite in memory.

```python
from uuid import UUID, uuid4
from ezstorages import sqlite
from ezstorages.sync import Ledger
from sqlmodel import Field, SQLModel, Session, create_engine


class Payment(SQLModel, table=True):
    id: UUID = Field(primary_key=True)
    customer: str
    amount: int


engine = create_engine("sqlite://")
sqlite.configure(engine)
SQLModel.metadata.create_all(engine)
```

## Record a payment

Sam leaves a €50 [refundable deposit](./postings#find-the-original-payment). The shop receives 5,000 cents in cash and owes Sam the same amount.

```python
payment_id = uuid4()
payment = Payment(id=payment_id, customer="Sam", amount=5_000)

with Session(engine) as session, session.begin():
    session.add(payment)
    ledger = Ledger(session)
    deposits = ledger["deposits"]
    cash = ledger["cash"]
    ledger.record(deposits >> cash(payment.amount), id=payment_id)
```

## Find a payment

Use the shared ID to look up the customer and the accounts affected.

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
