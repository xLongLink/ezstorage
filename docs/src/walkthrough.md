# Deposit to reversal in Python

Start with empty books. Copy the synchronous [SQLite](./sqlite#synchronous) or [PostgreSQL](./postgresql#synchronous) setup into a script. Append the examples below in order. They share the same `engine` and use cents throughout.

## Record a first entry

The [refundable deposit](./books#record-a-first-entry) increases Bank and Deposits by EUR 75 each. Pass 7,500 cents to `transfer()`. This example creates one UUID per event. In your application, use the stored event UUID for every [retry](./api#retry-the-same-event).

```python
from uuid import uuid4
from datetime import date
from ezstorages import Accounting
from sqlmodel import Session

deposit_id = uuid4()

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.transfer(
        debit="bank",
        credit="deposits",
        amount=7_500,
        date=date(2026, 1, 1),
        id=deposit_id,
        description="Refundable deposit",
    )
    print("Bank balance:", books.balance("bank"), "cents")
```

`Bank balance: 7500 cents` confirms the receipt. [Reopen the ledger](./api#reopen-a-ledger) to verify the liability before continuing.

## Post the settlement

Move EUR 10 to Reserve, then [settle the deposit](./postings) with a EUR 60 refund and EUR 15 fee. EZstorages uses positive debits and negative credits, so `7500 − 6000 − 1500 = 0` cents.

```python
reserve_id = uuid4()
settlement_id = uuid4()

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.transfer(
        debit="reserve",
        credit="bank",
        amount=1_000,
        date=date(2026, 1, 2),
        id=reserve_id,
        description="Move cash to reserve",
    )
    print(books.balance("bank"), books.balance("reserve"))

    settlement = {
        "date": date(2026, 1, 3),
        "description": "Refund deposit less earned fee",
        "postings": [("deposits", 7_500), ("bank", -6_000), ("fees", -1_500)],
    }
    original = books.post(id=settlement_id, **settlement)
    print(books.balance("bank"), books.balance("deposits"), books.balance("fees"))
```

| Output (cents) | Meaning |
| --- | --- |
| `6500 1000` | Bank holds EUR 65 and Reserve holds EUR 10. |
| `500 0 -1500` | Bank holds EUR 5. The liability is zero. The credit records EUR 15 of fee income. |

## Read the reports

Bank fell by EUR 70 over 2–3 January. Including the opening EUR 75 leaves EUR 5. Compare [movement and closing balance](./reports) before reversing the settlement.

```python
with Session(engine) as session, session.begin():
    books = Accounting(session)
    start = date(2026, 1, 2)
    end = date(2026, 1, 3)
    print(books.balance("bank", start=start, end=end), books.balance("bank", end=end))

    for row in books.trial_balance(end=end):
        print(row.account, row.debit, row.credit, row.net)
```

The first line, `-7000 500`, gives Bank’s movement and closing balance in cents. Compare the next four lines with the [trial balance rows](./reports#match-the-python-report). To inspect only the entries for 2–3 January, call `books.journal(start=start, end=end)` inside the transaction.

## Close January and reverse

Suppose the shop recorded the settlement by mistake. It never paid the refund or earned the fee. January is now closed. A [February reversal](./history#reverse-without-erasing) restores EUR 60 to Bank and the EUR 75 liability without changing January.

```python
reversal_id = uuid4()

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.close_period(date(2026, 1, 1), date(2026, 1, 31))
    print("Same entry:", books.post(id=settlement_id, **settlement) == original)

    try:
        books.post(id=uuid4(), **settlement)
    except ValueError:
        print("New January entry rejected")

    reversal = books.reverse(
        settlement_id,
        date=date(2026, 2, 1),
        id=reversal_id,
        description="Settlement recorded in error",
    )
    print("Linked:", reversal.reversal_of == original.id)
    print("Bank at January end:", books.balance("bank", end=date(2026, 1, 31)))
    print("Bank after reversal:", books.balance("bank"))

engine.dispose()
```

| Check | Result |
| --- | --- |
| Same January request | Returns the original entry |
| New UUID for a January entry | Rejected because January is closed |
| February reversal | Linked to original |
| Bank (cents) | January `500` → February `6500` |
