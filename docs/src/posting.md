# Posting journals

## Amounts

Positive amounts are debits. Negative amounts are credits.
Pass decimal strings, `Decimal` values, or integers. Floats, booleans, and
non-finite values are rejected.

Every journal must contain at least two nonzero postings whose amounts sum
exactly to zero. Posting accounts must belong to the selected ledger.
Amounts must fit two decimal places without rounding.

```python
from datetime import date
from ezstorage import schemas

journal = schemas.Journal(
    date=date(2026, 1, 15),
    key="invoice:1042",
    description="Invoice payment",
    postings=(schemas.Posting(account_id=cash.id, amount="125.50"), schemas.Posting(account_id=receivable.id, amount="-125.50")),
)
entry = await accounting.post(journal)
```

This assumes `accounting` is bound to an authorized ledger inside an active
transaction, and both accounts already exist.

## Idempotent retries

A journal key is unique within a ledger. Submit the same key, date, description,
ordered postings, and actor to receive the original entry.

```python
first = await accounting.post(journal)
retry = await accounting.post(journal)
assert retry.id == first.id
```

Reusing a key with a different payload or actor raises
`exceptions.IdempotencyError`. Changing posting order also changes the payload.
Keep the key and actor stable across retries.

## Corrections

Post a new balanced journal with a new key to correct an earlier entry.
ezstorage does not update posted journals, link corrections, or restrict how
many corrections can be posted. The host must enforce any closed-date or
backdating policy.

## Errors

Handle errors at your application's boundary. `AccountingError` covers
invalid accounting input or state; `IdempotencyError` is its subclass.
Pydantic validation failures remain `ValidationError`. Database failures retain
their native SQLAlchemy exception types.
