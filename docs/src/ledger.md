# Managing a ledger

Use one ledger ID per independent set of books. The Solution maps the ID to a
building or project and checks access before creating `Accounting`. A cost
center divides activity **within** those books; it is not an access boundary.

## Chart of accounts

Inside an active transaction, create a ledger once. Store the ID in the
Solution so later requests can reopen it.

```python
from datetime import date
from uuid import uuid4
from ezstorage import Accounting, schemas

ledger_id = uuid4()
books = Accounting(session, ledger_id, actor="user:42")
await books.create_ledger(currency="CHF")
bank = await books.create_account(code="1000", name="Bank", kind="cash")
rent = await books.create_account(code="6000", name="Rent", kind="expense")
accounts = await books.chart()
assert accounts == (bank, rent)
```

`chart()` orders accounts by code. Codes are unique per ledger. Choose `cash`
for bank and cash accounts, `asset` for other assets, or `liability`, `equity`,
`income` or `expense`. The default `unclassified` keeps an account visible while
flagging it for classification in [financial statements](./statements).

## Cost centers

Allocate this rent payment to the east wing:

```python
payment = await books.transfer(
    date=date(2026, 1, 5), key="rent:jan:east", description="January rent", debit=rent, credit=bank, amount="1200.00", cost_center="east"
)
east = schemas.ReportFilter(cost_center="east")
assert await books.balance(rent, east) == 1200
assert await books.balance(bank, east) == -1200
```

`transfer` assigns the center to both lines. For a shared invoice, use
`schemas.Posting(cost_center=...)` on each expense line and a single bank
credit. `journal(east)` returns whole matching entries so each entry still
balances. `trial_balance(east)` and `balance(account, east)` count only matching
lines. A partial allocation therefore need not balance on its own.

## Fiscal periods and corrections

Close January after review. If a duplicate payment is discovered later,
reverse it in February. The original entry remains in January.

```python
jan = await books.close_period(date(2026, 1, 1), date(2026, 1, 31))
assert await books.closed_periods() == (jan,)
undo = await books.reverse(payment.id, date=date(2026, 2, 1), key="undo:rent:jan:east", description="Duplicate rent payment")
assert undo.reversal_of == payment.id
assert await books.balance(bank, schemas.ReportFilter(end=jan.end)) == -1200
assert await books.balance(bank) == 0
```

For each original line $p_i$, the reversal posts $-p_i$, including any
foreign amount. To correct an amount, post the replacement with its own key
after reversing the original. Keep both calls in one host transaction and let
errors roll it back.

Both closing dates are inclusive. The lock prevents new entries, including
backdated corrections. Identical posting retries still return the original.
Repeated closes of the same interval return its audit record; other overlaps
are rejected. A close locks dates permanently; it does not move earnings to
equity. Post any required closing journals before locking the period.
