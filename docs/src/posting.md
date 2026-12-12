<script setup>
import TaxSplit from '../.vitepress/theme/TaxSplit.vue'
</script>

# Transfers and journals

| What happened? | What to do |
| --- | --- |
| A customer paid an invoice | [Transfer between two accounts](#two-account-transfers) |
| A sale includes VAT | [Split the receipt across three accounts](#compound-journals) |
| The request timed out | [Retry with the same key](#idempotent-retries) |
| You recorded the wrong amount | [Reverse the entry](#corrections) |

## Amounts

**One ledger · at least two nonzero lines · total zero.**

| Accepted | Rejected |
| --- | --- |
| `"12.50"`, `Decimal("12.50")`, `12` | `12.5` (float), `True`, `"NaN"`, `"12.501"` |

## Two-account transfers

**Invoice paid:** Bank +125.50 ↔ Receivables −125.50.

Use existing accounts inside an [active transaction](./getting-started).

```python
from datetime import date

await accounting.transfer(
    debit=bank,
    credit=receivable,
    amount="125.50",
    date=date(2026, 1, 15),
    key="invoice:1042",
    description="Invoice payment",
)
```

## Compound journals

**One sale, three lines.** Split the CHF receipt before calling `post()`.

<TaxSplit account="Bank" :tax="8.10" />

::: details Build the three-line journal

```python
from datetime import date
from ezstorages import schemas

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
```
:::

```python
entry = await accounting.post(journal)
```

[Calculate the VAT split](./calculations#vat-and-sales-tax).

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

### Undo a payment

Use `reverse()` to undo a payment or sale without deleting the original.
For the VAT example above, each signed amount changes sides:

| Account | Sale | Reversal | Combined |
| --- | ---: | ---: | ---: |
| Bank | +108.10 | −108.10 | 0.00 |
| Sales | −100.00 | +100.00 | 0.00 |
| Tax payable | −8.10 | +8.10 | 0.00 |

```python
reversal = await accounting.reverse(
    entry.id,
    date=date(2026, 1, 16),
    key="sale:1043:reversal",
    description="Incorrect sale",
)
assert reversal.reversal_of == entry.id
```

Post the corrected sale with a new key. If the original period is
[closed](./ledger.md#fiscal-periods-and-corrections), use a later open date.

## Errors

Handle errors at your application's boundary. `AccountingError` covers
invalid accounting input or state; `IdempotencyError` is its subclass.
Pydantic validation failures remain `ValidationError`. Database failures retain
their native SQLAlchemy exception types.
