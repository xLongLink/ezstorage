<script setup>
import TaxSplit from '../.vitepress/theme/TaxSplit.vue'
</script>

# Transfers and journals

Use `transfer()` for two accounts. Use `post()` to [split a payment](#compound-journals).

## Two-account transfers

A customer pays an invoice. **Bank +125.50 · Receivables −125.50**

::: details Record the payment in Python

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
:::

## Amounts

Use `"125.50"` instead of a float. Each entry must balance within one ledger.

::: details Accepted amounts and posting rules
Use at least two nonzero lines that add up to zero in an [active transaction](./database#session-ownership).

| Accepted | Rejected |
| --- | --- |
| `"12.50"`, `Decimal("12.50")`, `12` | `12.5` (float), `True`, `"NaN"`, `"12.501"` |
:::

## Compound journals

Split one sale into revenue and tax.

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
entry = await accounting.post(journal)
```
:::

[Calculate the VAT split](./calculations#vat-and-sales-tax).

## Retry a payment {#idempotent-retries}

Send the same entry with the same key. You’ll get the original back.

::: details What counts as the same entry?

```python
retry = await accounting.post(journal)
assert retry.id == entry.id
```

Changing the date, description, actor, postings or their order while reusing
the key raises `exceptions.IdempotencyError`.
:::

## Undo a payment {#corrections}

A reversal cancels the payment and keeps the original record.

| Account | Sale | Reversal | Combined |
| --- | ---: | ---: | ---: |
| Bank | +108.10 | −108.10 | 0.00 |
| Sales | −100.00 | +100.00 | 0.00 |
| Tax payable | −8.10 | +8.10 | 0.00 |

::: details Reverse the sale in Python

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
:::

::: details Error types

Handle errors at your application's boundary. `AccountingError` covers
invalid accounting input or state; `IdempotencyError` is its subclass.
Pydantic validation failures remain `ValidationError`. Database failures retain
their native SQLAlchemy exception types.
:::
