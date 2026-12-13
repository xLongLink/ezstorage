<SectionIntro>

# Balanced postings

Record a transfer between two accounts or split an entry across several accounts.

</SectionIntro>

A **posting** assigns a signed amount to one account. A **journal entry** groups the postings for one transaction with its date and purpose. In double-entry accounting, debits must equal credits. EZstorages checks that the signed [minor units](./amounts#major-and-minor-units) sum to zero in the base currency.

## A transfer has two sides

Start with the [EUR 75 deposit](./books#record-a-first-entry). On 2 January, move EUR 10 from Bank to Reserve. Both are `cash` accounts, so the transfer leaves total cash unchanged.

<Principle kind="transfer" />

`transfer()` takes a positive amount and two distinct accounts. It creates the signed postings and records them through `post()`.

## A journal can have more than two sides

On 3 January, assume you have earned EUR 15 of the deposit and refund EUR 60. A **compound entry** uses more than two postings. Debit Deposits to clear the liability, then credit Bank for the refund and Fees for income: `75 − 60 − 15 = 0`.

<Principle kind="postings" />

Run this script once beside `books.db`. It records both transactions.

<CodeExample>

```python
from datetime import date
from ezstorage import Accounting, database, schemas
from sqlalchemy.orm import Session


def record(books: Accounting) -> None:
    accounts = {account.code: account for account in books.chart()}
    bank = accounts["bank"]
    deposits = accounts["deposits"]
    reserve = books.create_account(code="reserve", kind="cash")
    income = books.create_account(code="fees", kind="income")

    books.transfer(
        debit=reserve,
        credit=bank,
        amount="10.00",
        date=date(2026, 1, 2),
        key="reserve:1",
        description="Move cash to reserve",
    )
    print(books.balance(bank), books.balance(reserve))

    settlement = schemas.Journal(
        date=date(2026, 1, 3),
        key="settlement:1",
        description="Refund deposit less earned fee",
        postings=(
            schemas.Posting(account_id=deposits.id, amount="75.00"),
            schemas.Posting(account_id=bank.id, amount="-60.00"),
            schemas.Posting(account_id=income.id, amount="-15.00"),
        ),
    )
    books.post(settlement)
    print(books.balance(bank), books.balance(deposits), books.balance(income))


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        record(books)
finally:
    engine.dispose()
```

<template #console>

```text
65.00 10.00
5.00 0.00 -15.00
```

</template>
</CodeExample>

Bank falls to EUR 65 after the transfer and EUR 5 after the refund. Deposits is now zero. The EUR 15 credit to Fees represents earned income.

`schemas.Journal` accepts 2–10,000 nonzero postings, a [retry key](./history#retry-the-same-event) of 1–255 characters and a description of 1–4,000 characters. Schemas reject unknown fields. `post()` returns an immutable `schemas.Entry` with its ID, actor, timestamp and source.

## Cost centers

A **cost center** is a host-defined label on postings, not another set of books. Supply `cost_center="maintenance"` to `transfer()` to label both sides, or set it on individual `schemas.Posting` values.

A filtered balance includes only matching postings. A filtered journal returns the entire entry if any posting matches. Cost centers do not restrict access.
