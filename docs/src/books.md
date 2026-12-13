<SectionIntro>

# Books and accounts

Choose what one set of books represents and which accounts track its transactions.

</SectionIntro>

Before recording money, decide what the records describe. An **accounting entity** is whatever keeps independent books: a company, restaurant, building, project or another host-defined unit. A **ledger** is its set of books. EZstorages stores one ledger in one database.

An **account** tracks one category within those books. The **chart of accounts** lists the categories available for postings. Creating Bank and Deposits adds two accounts to the same ledger, not two accounting entities.

<Principle kind="books" />

## Choose the boundary

The host application defines the entity, authorizes access and selects its database. Use separate databases for independent books. If a department or building belongs to existing books, a **cost center** can label its activity within that ledger instead.

| Host responsibility | Engine responsibility |
| --- | --- |
| Decide what an event means | Require balanced, nonzero postings |
| Choose the database, chart and currency | Store exact amounts and journal history |
| Authorize users and supply actors | Preserve who recorded each entry |
| Own business records and transactions | Recognize retries and enforce period locks |

## Start with an empty chart

`initialize(currency="EUR")` creates the database’s single settings row. It does not create accounts. The host supplies unique text codes and chooses each account’s `kind` for reporting.

| Kind | What it tracks | Increase | Decrease |
| --- | --- | --- | --- |
| `cash` | Cash and bank balances | Debit | Credit |
| `asset` | Other controlled resources or claims | Debit | Credit |
| `liability` | Amounts owed | Credit | Debit |
| `equity` | Residual interest after liabilities | Credit | Debit |
| `income` | Earnings | Credit | Debit |
| `expense` | Costs recognized in the period | Debit | Credit |
| `unclassified` | Accounts not yet classified | Depends on meaning | Depends on meaning |

**Debits** and **credits** are the two sides of an entry, not synonyms for increases and decreases. EZstorages represents debits as positive and credits as negative. Account codes do not determine kinds.

## Record a first entry

Assume EUR 75 arrives on 1 January 2026 and must later be repaid. Bank increases by EUR 75. A deposit liability increases by the same amount. No income has been earned.

<Equation :terms="[['Bank', '+75'], ['Deposits owed', '−75'], ['Sum', '0']]" operators="+=" />

Run the complete [first-entry script](./api#synchronous-script) once. It creates `books.db` and records this deposit. Then run this read-only script from the same directory:

<CodeExample>

```python
from ezstorage import Accounting, database
from sqlalchemy.orm import Session


engine = database.create_engine("sqlite:///./books.db")
try:
    with Session(engine) as session, session.begin():
        books = Accounting(session, actor="user:42")
        for account in books.chart():
            print(account.code, account.kind, books.balance(account))
finally:
    engine.dispose()
```

<template #console>

```text
bank cash 75.00
deposits liability -75.00
```

</template>
</CodeExample>

The negative liability is a credit balance, not a negative debt. Both account balances belong to the same books.

## Follow the examples

Keep this one database as you read. [Exact amounts](./amounts) explains inputs without changing it. [Balanced postings](./postings) adds a transfer and a compound entry. [Reports](./reports) reads those results, and [history controls](./history) demonstrates a later correction.

Run each write script once in that order. Read scripts can be repeated. The examples use EUR only to identify the units; no chart or industry workflow is required.
