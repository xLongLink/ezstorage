# Books and accounts

An **accounting entity** is a company, project or other unit that keeps independent records. Its **ledger** is its set of books. Use one database per ledger.

Your application authorizes access and selects the database.

## Choose account codes

An **account** tracks one category, such as cash. The **chart of accounts** lists the accounts your application allows. Your application defines and validates these codes. EZstorages stores the code directly on each posting, so no registration is required.

Use a stable code such as `bank`. EZstorages trims surrounding whitespace and accepts 1–255 characters. Codes are case-sensitive: `Bank` and `bank` have separate balances.

**Debits** and **credits** are the two sides of an entry. EZstorages represents debits as positive and credits as negative. A debit increases an asset or expense. A credit increases a liability, equity or income.

## Record a first entry

On 1 January 2026 you receive a refundable EUR 75 deposit. Pass `7500` to the engine because EUR 75 equals 7,500 cents. Because you owe the money back, record a liability rather than income. Debit Bank and credit Deposits. Both increase by EUR 75, and the entry balances: `75 − 75 = 0`.

```mermaid
flowchart LR
    payment("EUR 75") --> entry("Journal entry")
    entry --> bank("Bank<br/>Debit +75.00"):::output
    entry --> deposits("Deposits<br/>Credit −75.00"):::output
```

To run the lessons, save the `ledger.py` helper for [SQLite](./sqlite#synchronous) or [PostgreSQL](./postgresql#synchronous) once. It opens the selected books and commits the entry when the block succeeds. Run the following script beside it.

```python
from datetime import date
from ledger import open_books


with open_books() as books:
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

The script prints `Bank balance: 7500 cents`. [Reopen the ledger](./api#reopen-a-ledger) to verify the corresponding liability in a new session.

## Follow the examples

Use the same books for the remaining lessons. Run [balanced postings](./postings) once, then [read the reports](./reports) before [closing January and reversing the settlement](./history). The [exact amounts](./amounts) examples need no database.
