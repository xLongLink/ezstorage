# Books and accounts

An **accounting entity** is a company, project or other unit that keeps independent records. Its **ledger** is its set of books. Use one database per ledger.

Your application authorizes access and selects the database.

## Choose account codes

An **account** tracks one category, such as cash. The **chart of accounts** lists the accounts your application allows. Your application defines and validates these codes. EZstorages stores the code directly on each posting, so no registration is required.

Use a stable code such as `bank`. EZstorages trims surrounding whitespace and accepts 1–255 characters. Codes are case-sensitive: `Bank` and `bank` have separate balances.

**Debits** and **credits** are the two sides of an entry. EZstorages represents debits as positive and credits as negative. A debit increases an asset or expense. A credit increases a liability, equity or income.

## Record a first entry

On 1 January 2026 you receive a refundable EUR 75 deposit. Because you owe the money back, record a liability rather than income. Debit Bank and credit Deposits. Both increase by EUR 75, and the entry balances: `75 − 75 = 0`.

```mermaid
flowchart LR
    payment("EUR 75") --> entry("Journal entry")
    entry --> bank("Bank<br/>Debit +75.00"):::output
    entry --> deposits("Deposits<br/>Credit −75.00"):::output
```

Install EZstorages with Python 3.12 or later:

```sh
pip install ezstorages
```

Save this script as `deposit.py` in a directory without `books.db`. Run `python deposit.py` once.

```python
from datetime import date
from ezstorages import Accounting, database
from sqlmodel import SQLModel
from sqlalchemy.orm import Session


engine = database.create_engine("sqlite:///./books.db")
try:
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        books.initialize(currency="EUR")
        books.transfer(
            debit="bank",
            credit="deposits",
            amount="75.00",
            date=date(2026, 1, 1),
            key="deposit:1",
            description="Refundable deposit",
        )
        balance = books.balance("bank")
    print("Bank balance:", balance, "EUR")
finally:
    engine.dispose()
```

`session.begin()` starts a **transaction**. A successful exit saves the settings and deposit together. An exception that leaves the block discards those changes. The `actor` identifies who recorded the deposit.

## Follow the examples

Keep `books.db` in the same directory for the remaining lessons:

1. [Exact amounts](./amounts) uses no database.
2. [Balanced postings](./postings) adds a transfer and a settlement. Run it once.
3. [Balances and reports](./reports) reads the January results.
4. [Retries and corrections](./history) closes January and reverses the settlement in February.
