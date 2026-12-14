# Application integration

Save the business record and its journal entry in the same transaction. Pass your application's session to `Accounting`. If an exception leaves `session.begin()`, both writes roll back.

## Record a payment

A customer pays EUR 40 toward an invoice. Debit Bank by 4,000 cents and credit Receivables. The invoice already recorded the income.

Use the synchronous [SQLite](./databases#synchronous-sqlite) or [PostgreSQL](./databases#synchronous-postgresql) engine with an empty database.

```python
from datetime import date
from uuid import UUID, uuid4
from ezstorages import Accounting
from sqlmodel import Field, SQLModel, Session

class Payment(SQLModel, table=True):
    id: UUID = Field(primary_key=True)
    received: date
    amount: int

SQLModel.metadata.create_all(engine)

payment_id = uuid4()
received = date(2026, 1, 8)
amount = 4_000

with Session(engine) as session, session.begin():
    payment = session.get(Payment, payment_id)
    if payment is None:
        payment = Payment(id=payment_id, received=received, amount=amount)
        session.add(payment)
    elif (payment.received, payment.amount) != (received, amount):
        raise ValueError("Conflicting payment details")

    books = Accounting(session)
    books.transfer(
        id=payment.id,
        date=payment.received,
        description="Invoice payment",
        debit="bank",
        credit="receivables",
        amount=payment.amount,
    )
    print(books.balance("bank"))  # 4000
```

## Retry a payment

Repeat only the `with` block. `session.get()` finds the payment, and `transfer()` returns the [existing entry](./api#retry-the-same-event). Bank stays at 4,000 cents.

Use one stable UUID per payment. Two payments on the same invoice need different UUIDs. For external payments, enforce uniqueness on the provider and payment reference together.

If concurrent requests race to insert the same payment, roll back the losing transaction and retry with the same UUID.
