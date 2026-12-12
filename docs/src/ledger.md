# Ledgers and accounts

**Separate books?** Use ledgers. **Separate costs within one building?** Use cost centers.

<svg class="lesson" viewBox="0 0 420 200" role="img" aria-label="Buildings A and B have separate ledgers. Each ledger has its own east and west wing cost centers.">
  <g text-anchor="middle">
    <g id="building">
      <path d="M76 75V21H119V75M119 40H138V75M60 75H152" fill="none" stroke="currentColor" stroke-width="2"/>
      <path d="M84 32H92M102 32H110M84 44H92M102 44H110M84 56H92M102 56H110M125 51H132M125 62H132" stroke="currentColor" stroke-width="5"/>
      <path fill="none" stroke="currentColor" stroke-dasharray="4 4" d="M106 117V138H60V151M106 138H152V151"/>
      <text x="60" y="177">East</text><text x="152" y="177">West</text>
    </g>
    <use href="#building" x="208"/>
    <path class="trace" d="M210 16V184"/>
    <rect class="debit-box" x="20" y="82" width="172" height="35" rx="7"/>
    <rect class="credit-box" x="228" y="82" width="172" height="35" rx="7"/>
    <text x="106" y="105">Ledger A</text><text x="314" y="105">Ledger B</text>
  </g>
</svg>

## Chart of accounts

Authorize access first. Create each ledger once and save its ID.

::: details Create the ledger in an active session

```python
from datetime import date
from uuid import uuid4
from ezstorages import Accounting, schemas

ledger_id = uuid4()
accounting = Accounting(session, ledger_id, actor="user:42")
await accounting.create_ledger(currency="CHF")
```
:::

```python
bank = await accounting.create_account(code="1000", name="Bank", kind="cash")
rent = await accounting.create_account(code="6000", name="Rent", kind="expense")
```

`chart()` sorts by code. Codes are unique within a ledger.
[Account kinds](./guide#debits-and-credits) determine how reports group balances.

## Cost centers

Tag a rent payment with `cost_center="east"`, then check the total.

::: details Record the rent payment

```python
payment = await accounting.transfer(
    debit=rent,
    credit=bank,
    amount="1200.00",
    cost_center="east",
    date=date(2026, 1, 5),
    key="rent:jan:east",
    description="January rent",
)
```
:::

```python
east = schemas.ReportFilter(cost_center="east")
print(await accounting.balance(rent, east))  # 1200.00
```

`transfer` tags both lines. For shared costs, tag individual postings instead.

| Filter by `east` | Includes |
| --- | --- |
| `journal(east)` | Whole entries with an East line |
| `trial_balance(east)` | East lines only; totals may differ |
| `balance(bank, east)` | East lines on Bank only |

## Fiscal periods and corrections

**Closing a period permanently locks its dates.** Post closing journals first.

<svg class="lesson" viewBox="0 0 420 134" role="img" aria-label="January stays locked with a 1200 payment. A February reversal restores the balance to zero.">
  <rect x="12" y="12" width="196" height="110" rx="9" class="credit-box"/>
  <rect x="212" y="12" width="196" height="110" rx="9" class="debit-box"/>
  <g text-anchor="middle">
    <text x="110" y="40">January · locked</text><text x="310" y="40">February · open</text>
    <path d="M110 65H310" class="trace"/>
    <circle cx="110" cy="65" r="6" fill="var(--credit)"/><circle cx="310" cy="65" r="6" fill="var(--inflow)"/>
    <text x="110" y="99">Payment −1,200</text><text x="310" y="99">Reversal +1,200</text>
  </g>
</svg>

```python
await accounting.close_period(date(2026, 1, 1), date(2026, 1, 31))
```

::: details Reverse the payment in February

```python
await accounting.reverse(
    payment.id,
    date=date(2026, 2, 1),
    key="undo:rent:jan:east",
    description="Duplicate rent payment",
)
print(await accounting.balance(bank))  # 0.00
```

Reversal negates every line, including foreign amounts. Post a replacement
with a new key in the same transaction.

Both boundaries are inclusive. Identical posting and closing retries return
the original record. Other overlaps fail. Closing does not transfer earnings.
:::
