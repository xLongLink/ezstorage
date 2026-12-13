<SectionIntro>

# Books and accounts

Create a set of books and record a refundable deposit.

</SectionIntro>

An **accounting entity** is a company, project or other unit that keeps independent records. Its **ledger** is its set of books. Use one database per ledger.

Your application authorizes access and selects the database. To track a department within the same books, label its activity with a [cost center](./postings#cost-centers).

## Start with an empty chart

An **account** tracks one category, such as cash. The **chart of accounts** lists all accounts in the ledger. It starts empty. Give each account a unique text code and choose its `kind` for reporting. EZstorages does not infer the kind from the code.

**Debits** and **credits** are the two sides of an entry. EZstorages represents debits as positive and credits as negative. Which side increases an account depends on its kind.

| Kind | What it tracks | Increase | Decrease |
| --- | --- | --- | --- |
| `cash` | Cash and bank balances | Debit | Credit |
| `asset` | Other controlled resources or claims | Debit | Credit |
| `liability` | Amounts owed | Credit | Debit |
| `equity` | Residual interest after liabilities | Credit | Debit |
| `income` | Earnings | Credit | Debit |
| `expense` | Costs recognized in the period | Debit | Credit |
| `unclassified` | Accounts not yet classified | Depends on meaning | Depends on meaning |

## Record a first entry

On 1 January 2026 you receive a refundable EUR 75 deposit. Because you owe the money back, record a liability rather than income. Debit Bank and credit Deposits. Both increase by EUR 75, and the entry balances: `75 − 75 = 0`.

<Principle kind="books" />

Install EZstorages with Python 3.12 or later:

```sh
python -m pip install ezstorages
```

Save this script as `deposit.py` in a directory without `books.db`. Run `python deposit.py` once.

<CodeExample>

```python
from datetime import date
from ezstorage import Accounting, database, models
from sqlalchemy.orm import Session


engine = database.create_engine("sqlite:///./books.db")
try:
    models.Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        books.initialize(currency="EUR")
        bank = books.create_account(code="bank", kind="cash")
        deposits = books.create_account(code="deposits", kind="liability")
        books.transfer(
            debit=bank,
            credit=deposits,
            amount="75.00",
            date=date(2026, 1, 1),
            key="deposit:1",
            description="Refundable deposit",
        )
        balance = books.balance(bank)
    print("Bank balance:", balance, "EUR")
finally:
    engine.dispose()
```

<template #console>

```text
Bank balance: 75.00 EUR
```

</template>
</CodeExample>

`session.begin()` starts a **transaction**. A successful exit saves the settings, accounts and deposit together. An exception that leaves the block discards those changes. The `actor` identifies who recorded the deposit.

## Follow the examples

Keep `books.db` in the same directory for the remaining lessons:

1. [Exact amounts](./amounts) uses no database.
2. [Balanced postings](./postings) adds a transfer and a settlement. Run it once.
3. [Balances and reports](./reports) reads the January results.
4. [Retries and corrections](./history) closes January and reverses the settlement in February.
