# Deposit to reversal in Python

Create `engine` with the synchronous [SQLite](./sqlite#synchronous) or [PostgreSQL](./postgresql#synchronous) setup. Start with empty books and run these examples in order in one Python session.

## Record a first entry

The [refundable deposit](./books#record-a-first-entry) increases Bank and Deposits by EUR 75 each. Pass 7,500 cents to `transfer()`.

```python
from datetime import date
from ezstorages import Accounting
from sqlmodel import Session

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.transfer(
        debit="bank",
        credit="deposits",
        amount=7_500,
        date=date(2026, 1, 1),
        key="deposit:1",
        description="Refundable deposit",
    )
    print("Bank balance:", books.balance("bank"), "cents")
```

`Bank balance: 7500 cents` confirms the receipt. [Reopen the ledger](./api#reopen-a-ledger) to verify the liability before continuing.

## Post the settlement

Move EUR 10 to Reserve, then [settle the deposit](./postings) with a EUR 60 refund and EUR 15 fee. EZstorages uses positive debits and negative credits, so `7500 − 6000 − 1500 = 0` cents.

```python
from datetime import date
from ezstorages import Accounting, schemas
from sqlmodel import Session

with Session(engine) as session, session.begin():
    books = Accounting(session)
    books.transfer(
        debit="reserve",
        credit="bank",
        amount=1_000,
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
            schemas.Posting(account="deposits", amount=7_500),
            schemas.Posting(account="bank", amount=-6_000),
            schemas.Posting(account="fees", amount=-1_500),
        ),
    )
    books.post(settlement)
    print(books.balance("bank"), books.balance("deposits"), books.balance("fees"))
```

`6500 1000` shows Bank and Reserve after the transfer. `500 0 -1500` shows the remaining bank balance, cleared liability and fee income in cents.

## Read the reports

Bank fell by EUR 70 over 2–3 January. Including the opening EUR 75 leaves EUR 5. Compare [movement and closing balance](./reports) before reversing the settlement.

```python
from datetime import date
from ezstorages import Accounting
from sqlmodel import Session

with Session(engine) as session, session.begin():
    books = Accounting(session)
    start = date(2026, 1, 2)
    end = date(2026, 1, 3)
    print(books.balance("bank", start=start, end=end), books.balance("bank", end=end))

    for row in books.trial_balance(end=end):
        print(row.account, row.debit, row.credit, row.net)
```

`-7000 500` gives movement and closing balance in cents. The Bank row includes the opening deposit. Use `books.journal(start=start, end=end)` to inspect only the movements.

## Close January and reverse

An identical [retry](./api#retry-the-same-event) still succeeds after closing. A [February reversal](./history#reverse-without-erasing) restores EUR 60 to Bank without changing January.

```python
from datetime import date
from ezstorages import Accounting, schemas
from sqlmodel import Session

with Session(engine) as session, session.begin():
    books = Accounting(session)
    original = next(entry for entry in books.journal() if entry.key == "settlement:1")
    retry = schemas.Journal.model_validate(original, from_attributes=True)
    books.close_period(date(2026, 1, 1), date(2026, 1, 31))
    print("Same entry:", books.post(retry).id == original.id)

    try:
        books.post(retry.model_copy(update={"key": "settlement:late"}))
    except ValueError:
        print("New January entry rejected")

    reversal = books.reverse(
        original.id,
        date=date(2026, 2, 1),
        key="settlement:1:reverse",
        description="Settlement recorded in error",
    )
    print("Linked:", reversal.reversal_of == original.id)
    print("Bank at January end:", books.balance("bank", end=date(2026, 1, 31)))
    print("Bank after reversal:", books.balance("bank"))
```

| Check | Result |
| --- | --- |
| January retry / new key | Same ID / rejected |
| February reversal | Linked to original |
| Bank (cents) | January `500` → February `6500` |
