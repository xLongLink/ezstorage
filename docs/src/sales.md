<script setup>
import TaxSplit from '../.vitepress/theme/TaxSplit.vue'
</script>

# Net proceeds from sales of goods and services

- Revenues from sales of products (manufacturing)
- [Revenues from sales of goods (trade)](#compound-journals)
- Revenues from services
- Other operating income
- internal production of tangible fixed assets
- Internal consumption
- Reduction in revenues
- Losses from bad debts, changes in value adjustments on trade receivables
- VAT net tax rate
- Changes in warranty provision
- Changes of inventories of finished goods
- Changes of inventories of unfinished goods
- Changes of inventories of non-invoiced services

## Transactions and journals

A transaction is a business event, like a deposit or a sale. A journal entry records which accounts changed.

### Two-account transfers

The owner deposits CHF 1,000. In a [new ledger](#open-a-temporary-ledger), `transfer()` records both sides from one positive amount.

<Flow :steps="[['Capital · credit', '−1,000', 'wallet'], ['Bank · debit', '+1,000', 'bank']]" />

```python
bank = await accounting.create_account(code="bank", name="Bank", kind="cash")
capital = await accounting.create_account(code="capital", name="Capital", kind="equity")

await accounting.transfer(
    debit=bank,
    credit=capital,
    amount="1000.00",
    date=date(2026, 1, 1),
    key="deposit:1",
    description="Owner deposit",
)
print(await accounting.balance(bank))  # 1000.00
```

### Amounts

Pass francs to `transfer()`, not cents. If a payment provider sends integer cents, convert them first.

<Flow :steps="[['Provider', '10,810 cents', 'coins'], ['Payment', 'CHF 108.10', 'cash']]" />

```python
from ezstorages import money

receipt = money.amount(10810)
print(receipt)  # 108.10
print(money.units(receipt))  # 10810
print(money.decimal("108.10") == receipt)  # True
```

Use a decimal string, `Decimal` or integer for exact amounts. `money.decimal()` rejects floats and booleans. `money.units()` rejects fractions of a cent and values beyond ±9,000,000,000,000,000,000 minor units.

### Compound journals

The customer pays CHF 108.10. The business earns CHF 100 and owes CHF 8.10 in VAT. Each `Posting` pairs an account ID with its signed amount.

<TaxSplit account="Bank" :tax="8.10" />

```python
from ezstorages import schemas

revenue = await accounting.create_account(code="revenue", name="Revenue", kind="income")
vat = await accounting.create_account(
    code="vat-payable", name="VAT payable", kind="liability"
)

lines = (
    schemas.Posting(account_id=bank.id, amount=receipt),
    schemas.Posting(account_id=revenue.id, amount="-100.00"),
    schemas.Posting(account_id=vat.id, amount="-8.10"),
)
print(sum(line.amount for line in lines))  # 0.00
```

### Save the sale

`Journal` groups the lines under one date, description and unique key. `post()` saves them together and returns an `Entry` with an ID, actor and recording time.

<Flow :steps="[['Posting', '3 lines', 'bill'], ['Journal', '1 sale', 'file'], ['Entry', 'Saved', 'book']]" />

```python
journal = schemas.Journal(
    date=date(2026, 1, 15),
    key="sale:1043",
    description="Cash sale including tax",
    postings=lines,
)
entry = await accounting.post(journal)
print(await accounting.balance(bank))  # 1108.10
```

Journals accept 2–10,000 lines, a key of 1–255 characters and a description of 1–4,000 characters. The schemas are immutable and reject unknown fields.

### Retry a payment {#idempotent-retries}

The connection drops before you see confirmation. Send the same sale again with its original key to avoid counting it twice.

<Flow :steps="[['Original', 'sale:1043', 'bill'], ['Retry', 'sale:1043', 'bill'], ['Recorded', 'Once', 'check']]" />

```python
retry = await accounting.post(journal)
print(retry.id == entry.id)  # True
print(await accounting.balance(bank))  # 1108.10
```

### Conflicting receipts

Reusing a key with a different description or actor could hide a second sale. EZstorages rejects the change.

<Flow :steps="[['Same key', 'Edited sale', 'bill'], ['Result', 'Rejected', 'lock']]" />

```python
from ezstorages import exceptions

changed = journal.model_copy(update={"description": "Different sale"})
try:
    await accounting.post(changed)
except exceptions.IdempotencyError:
    print("This key already belongs to a different entry.")
```

`IdempotencyError` is a specific `AccountingError`. Validation and database errors pass through unchanged.

### Undo a payment {#corrections}

The sale was entered by mistake. A reversal offsets all three lines and keeps the original receipt in the journal.

<Flow :steps="[['Bank', '1,108.10', 'bank'], ['Reversal', '108.10', 'bill'], ['Bank', '1,000.00', 'bank']]" operators="−=" />

```python
reversal = await accounting.reverse(
    entry.id,
    date=date(2026, 1, 16),
    key="sale:1043:reversal",
    description="Incorrect sale",
)
print(reversal.reversal_of == entry.id)  # True
print(await accounting.balance(bank))  # 1000.00
```

Use a new key and an [open date](./accounts#corrections) for the correction.

<!--@include: ../examples/invoices.md-->

<!--@include: ../examples/start.md-->

<!--@include: ../examples/end.md-->
