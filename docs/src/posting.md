# Posting journals

## Amounts

Positive amounts are debits. Negative amounts are credits.
Pass decimal strings, `Decimal` values, or integers. Floats, booleans, and
non-finite values are rejected.

Every journal must contain at least two nonzero postings whose amounts sum
exactly to zero. Posting accounts must belong to the selected ledger.
Amounts must fit two decimal places without rounding.

$$
\sum \text{signed posting amounts} = 0
$$

## Two-account transfers

Use a positive amount and name the debit and credit accounts explicitly:

```python
from datetime import date

entry = await accounting.transfer(
    date=date(2026, 1, 15), key="invoice:1042", description="Invoice payment", debit=bank, credit=receivable, amount="125.50"
)
```

This produces `+125.50` on bank and `-125.50` on receivables. Both are assets:
bank increases while the customer's outstanding debt decreases.

Examples assume `accounting` is bound to an authorized ledger inside an active
transaction, and the referenced accounts already exist.

## Compound journals

Use `post()` when a business event needs more than two lines.
For example, a CHF 108.10 payment settles CHF 100.00 of revenue and CHF 8.10 of
tax payable. The tax amount is supplied by the caller, not calculated by posting.

```python
from datetime import date
from ezstorage import schemas

journal = schemas.Journal(
    date=date(2026, 1, 15),
    key="sale:1043",
    description="Cash sale including tax",
    postings=(
        schemas.Posting(account_id=bank.id, amount="108.10"),
        schemas.Posting(account_id=revenue.id, amount="-100.00"),
        schemas.Posting(account_id=tax_payable.id, amount="-8.10"),
    ),
)
entry = await accounting.post(journal)
```

$$
108.10 - 100.00 - 8.10 = 0
$$

Pass strings or `Decimal`, not `108.10` as a Python float. See
[calculations](./calculations.md) for precision and rounding examples.

## Idempotent retries

A journal key is unique within a ledger. Submit the same key, date, description,
ordered postings, and actor to receive the original entry.

```python
retry = await accounting.post(journal)
assert retry.id == entry.id
```

Reusing a key with a different payload or actor raises
`exceptions.IdempotencyError`. Changing posting order also changes the payload.
Keep the key and actor stable across retries.

## Corrections

Use `reverse()` to offset the sale and keep a link to the original:

```python
reversal = await accounting.reverse(entry.id, date=date(2026, 1, 16), key="sale:1043:reversal", description="Incorrect sale")
assert reversal.reversal_of == entry.id
```

The reversal posts `-108.10` to bank, `100.00` to revenue, and `8.10` to tax
payable. Post the corrected sale with a new key. If the original period is
[closed](./ledger.md#fiscal-periods-and-corrections), use a later open date.

## Errors

Handle errors at your application's boundary. `AccountingError` covers
invalid accounting input or state; `IdempotencyError` is its subclass.
Pydantic validation failures remain `ValidationError`. Database failures retain
their native SQLAlchemy exception types.
