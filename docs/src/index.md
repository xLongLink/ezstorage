# ezstorage

An asynchronous double-entry accounting engine for Python. Embed it in your
application's SQLAlchemy session, including a LongLink Solution.

## Post a transfer

```python
from datetime import date
from ezstorage import Accounting

async with session.begin():
    accounting = Accounting(session, ledger_id, actor="user:42")
    await accounting.create_ledger(currency="CHF")
    bank = await accounting.create_account(code="1000", name="Bank", kind="cash")
    capital = await accounting.create_account(code="3000", name="Capital", kind="equity")
    await accounting.transfer(
        date=date(2026, 1, 1), key="capital:1", description="Initial capital", debit=bank, credit=capital, amount="1000.00"
    )
    balances = await accounting.trial_balance()
```

The application supplies `session` and a new `ledger_id`. The transaction commits
both accounts and the journal together. Bank receives a debit of CHF 1,000.00;
capital receives an equal credit.

## Learn and integrate

- [Getting started](./getting-started.md): install, configure a database, and run a complete example.
- [Accounting basics](./guide.md): understand debits, credits, and balanced journals.
- [Ledgers and accounts](./ledger.md): organize your chart of accounts.
- [Posting journals](./posting.md): transfers, compound entries, and safe retries.
- [Calculations](./calculations.md): work through exact monetary calculations.
- [Reports](./reports.md) and [financial statements](./statements.md): read and interpret posted data.
- [Console](./console.md): explore the accounting workflow.
- [Database and migrations](./database.md): SQLite, PostgreSQL, and LongLink SDK integration.
- [API reference](./api.md): public methods, schemas, and errors.

## Scope

Requires Python 3.12+. The package is under development and has not been published
to PyPI. Use SQLite locally or PostgreSQL for concurrent application workloads.

Amounts use exact two-decimal arithmetic. Each ledger balances in one base
currency and can retain original foreign amounts.
The host application owns authentication, ledger authorization, migrations, and
closed-date policies. Ledger scoping does not grant or check user permissions.
