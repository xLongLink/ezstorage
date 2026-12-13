<SectionIntro>

# Balanced postings

Record a transfer between two accounts or split an entry across several accounts.

</SectionIntro>

A **journal entry** records the date, purpose and postings for one transaction. A **posting** assigns a signed amount to one account. An entry must contain at least two nonzero postings whose base-currency minor units sum to zero.

This is **double-entry accounting**. It keeps the record balanced but cannot establish that the host selected the correct accounts or recorded every event.

<Principle kind="postings" />

## A transfer has two sides

Start with the EUR 75 deposit from [books and accounts](./books#record-a-first-entry). Move EUR 10 from Bank to a reserve bank account in the same books. Both accounts have kind `cash`: Reserve increases by a debit and Bank decreases by a credit.

<Flow :steps="[['Credit Bank', '−EUR 10', 'bank'], ['Debit Reserve', '+EUR 10', 'bank']]" />

Save the following script and run it once from the directory containing `books.db`. Do not repeat initialization.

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

`transfer()` accepts a positive amount and two distinct accounts. It builds the two signed postings and uses the same posting path as `post()`.

## A journal can have more than two sides

The second part of the script assumes the host has determined that EUR 15 of the deposit is now earned. It refunds the other EUR 60. A **compound entry** records all three effects together:

Debit Deposits EUR 75 to remove the liability. Credit Bank EUR 60 for the refund and Fees EUR 15 for income. The signed total is `75 − 60 − 15 = 0`.

The recognition decision belongs to the host. The engine checks the accounts, amounts, retry key and period before appending the entry. It returns an immutable `schemas.Entry` with its ID, actor, timestamp and source.

`schemas.Journal` accepts 2–10,000 postings. Keys contain 1–255 characters and descriptions 1–4,000 characters. Schemas reject unknown fields.

## Cost centers

A **cost center** is a host-defined label on postings, not another set of books. Supply `cost_center="maintenance"` to `transfer()` to label both sides, or set it on individual `schemas.Posting` values.

A cost-center balance includes only matching lines. A cost-center journal selection includes the complete entry if any line matches. It is not an authorization boundary.

Next, inspect the results in [balances and reports](./reports).
