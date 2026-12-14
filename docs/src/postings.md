# Balanced postings

A **posting** assigns a signed amount to one account. A **journal entry** groups the postings for one transaction with its date and purpose. In double-entry accounting, debits must equal credits. EZstorages checks that the signed [minor units](./amounts#major-and-minor-units) sum to zero in the base currency.

## A transfer has two sides

Start with the [EUR 75 deposit](./books#record-a-first-entry). On 2 January, move EUR 10 from Bank to Reserve. Both are `cash` accounts, so the transfer leaves total cash unchanged.

```mermaid
flowchart LR
    bank("Bank<br/>Credit −10.00") --> reserve("Reserve<br/>Debit +10.00"):::output
```

`transfer()` takes a positive amount and two distinct accounts. It creates the signed postings and records them through `post()`.

## A journal can have more than two sides

On 3 January, assume you have earned EUR 15 of the deposit and refund EUR 60. A **compound entry** uses more than two postings. Debit Deposits to clear the liability, then credit Bank for the refund and Fees for income: `75 − 60 − 15 = 0`.

```mermaid
flowchart LR
    deposits("Deposits<br/>Debit +75.00") --> entry("Journal entry<br/>settlement:1")
    entry --> bank("Bank<br/>Credit −60.00"):::output
    entry --> fees("Fees<br/>Credit −15.00"):::output
```

Run this script once beside `books.db` and `sqlite_setup.py`. It records both transactions.

```python
from datetime import date
from ezstorages import Accounting, schemas
from sqlmodel import Session, create_engine
from sqlite_setup import configure_sqlite


def record(books: Accounting) -> None:
    books.transfer(
        debit="reserve",
        credit="bank",
        amount="10.00",
        date=date(2026, 1, 2),
        key="reserve:1",
        description="Move cash to reserve",
    )
    print(books.balance("bank"), books.balance("reserve"))

    settlement = schemas.Journal(
        date=date(2026, 1, 3),
        key="settlement:1",
        description="Refund deposit less earned fee",
        postings=(
            schemas.Posting(account="deposits", amount="75.00"),
            schemas.Posting(account="bank", amount="-60.00"),
            schemas.Posting(account="fees", amount="-15.00"),
        ),
    )
    books.post(settlement)
    print(books.balance("bank"), books.balance("deposits"), books.balance("fees"))


engine = create_engine("sqlite:///./books.db")
configure_sqlite(engine)
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session)
        record(books)
finally:
    engine.dispose()
```

Bank falls to EUR 65 after the transfer and EUR 5 after the refund. Deposits is now zero. The EUR 15 credit to Fees represents earned income.

`schemas.Journal` accepts 2–10,000 nonzero postings, a [retry key](./history#retry-the-same-event) of 1–255 characters and a description of 1–4,000 characters. Schemas reject unknown fields. `post()` returns an immutable `schemas.Entry` with its ID and recording timestamp.
