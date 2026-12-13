# Host integration

A **host** is the application that calls EZstorages. It decides which events have accounting consequences. For example, taking a restaurant order and collecting payment are different events. The restaurant decides when to recognize revenue.

<Flow :steps="[['Host event', 'Payment', 'bill'], ['Host mapping', 'Postings', 'file'], ['Engine', 'Journal', 'book']]" />

## Set up the books

1. Decide what keeps independent books. Provision one database per accounting entity. A database can also hold that entity’s business tables.
2. Create the [accounting tables](./api#database-setup) through the host’s schema setup or migrations. Initialize once with the chosen base currency.
3. Create the accounts the host needs. Choose codes for lookup and kinds for reporting. Save their IDs or read `chart()` to resolve codes.

For each request, authorize the operation and select the corresponding database. Supply an actor for the audit trail and a stable key for each journal entry. A key such as `payment:87` identifies the event across retries. The host must also protect its own business records against duplicate requests.

## Compound entries

Suppose a restaurant receives EUR 120 for meals on 1 January 2026. Assume payment and revenue recognition coincide and the price includes 20% tax. Net revenue is `120 ÷ 1.20 = 100` and tax owed is `120 − 100 = 20`. A **compound entry** records all three postings together.

<Equation :terms="[['Till', '+120'], ['Meals', '−100'], ['Tax owed', '−20'], ['Sum', '0']]" operators="++=" />

This standalone example uses [the synchronous API](./api#synchronous-script). The host selects the rate and accounts. `calculate_tax()` performs the arithmetic. `post()` checks and saves the entry.

```python
from datetime import date
from ezstorage import Accounting, calculations, reports, run, schemas


def receipt(books: Accounting) -> None:
    books.initialize(currency="EUR")
    till = books.create_account(code="till", kind="cash")
    meals = books.create_account(code="meals", kind="income")
    tax = books.create_account(code="tax-due", kind="liability")

    split = calculations.calculate_tax("120.00", "0.20", inclusive=True)
    journal = schemas.Journal(
        date=date(2026, 1, 1),
        key="payment:87",
        description="Meal payment",
        postings=(
            schemas.Posting(account_id=till.id, amount=split.gross),
            schemas.Posting(account_id=meals.id, amount=split.net.copy_negate()),
            schemas.Posting(account_id=tax.id, amount=split.tax.copy_negate()),
        ),
    )
    books.post(journal)
    income = reports.income_statement(books.trial_balance())
    print(books.balance(till), income.total_income)


run("sqlite+aiosqlite:///:memory:", receipt, actor="checkout:7", create_tables=True)
```

```text
120.00 100.00
```

Only EUR 100 is income. The remaining EUR 20 is a liability. If no tax is due, omit the zero posting and use `transfer()` for the two remaining accounts.

## LongLink Solutions

Use the [async API](./api#async-application) when the business record and journal must commit together. The following boundaries also apply to other SQLAlchemy and SQLModel hosts.

- **Session.** LongLink supplies `context.database`, a request-scoped SQLModel `AsyncSession`. Use it only when it connects to the authorized entity’s database. A separate database cannot participate in the same local transaction.
- **Actor.** After authorization, bind `Accounting(context.database, actor=str(context.user.id))` from `ezstorage.asyncio` for a signed-in user. `context.user` may be absent. In that case the Solution must authorize a service identity or reject the operation.
- **Transaction.** A user lookup can already have started a transaction. Join it rather than calling `begin()` again. If none exists, the host starts one. Save the business record and call `await books.post(journal)` in that transaction. The host commits both or rolls both back on failure. Request cleanup closes the session; it does not commit changes.
- **Schema.** The SDK uses `SQLModel.metadata` for migrations and test setup. Include `ezstorage.models.Base.metadata` alongside it in Alembic’s `target_metadata` and create both sets of tables in test setup. Review and apply revisions through the host.
- **SQLite.** Enable `PRAGMA foreign_keys=ON` on each connection before any writes. Once a write transaction is active, SQLite cannot enable it for that transaction. The engine rejects accounting writes in that state.

## Migrating Python callers

The distribution is `ezstorages`. Import Python modules from `ezstorage`. Async callers previously importing `Accounting` from `ezstorages` must use `ezstorage.asyncio.Accounting`. Pass account fields directly to `create_account()` instead of passing an `AccountConfig`. Use `account_id=` to retain a host-supplied UUID.

Replace `taxable_journal()` with the host mapping above. These Python changes do not alter the single-ledger tables.
