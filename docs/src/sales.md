<script setup>
import TaxSplit from '../.vitepress/theme/TaxSplit.vue'
</script>

# Net proceeds from sales of goods and services

When a customer pays for a chair, how much of the payment has the shop earned? The answer depends on the agreed price and whether the shop collects tax on behalf of the government.

**Net sales** are the revenue from goods and services after deducting returns and discounts. The shop excludes value added tax (VAT) from revenue because it owes the tax it collects to the tax authority.

<Concept src="/sales.webp" alt="A customer pays for a chair. The counter shows a large share of the payment beside a chair symbol and a smaller share beside a government building symbol.">
  Of the CHF 108.10 the customer pays, CHF 100 is <strong>net sales</strong>. The other CHF 8.10 is <strong>VAT owed</strong> to the tax authority.
</Concept>

## Accounts in this class

### 3000 Revenues from sales of products (manufacturing)

Did the shop make the chair or buy it ready for resale? If it made the chair, the selling price before tax belongs to manufacturing revenue. The timber used to build it is a [raw material](./cost-of-materials#raw-materials), not a deduction from the selling price.

### 3200 Revenues from sales of goods (trade)

For a chair bought ready to sell, the shop records trading revenue. We will follow one cash sale from the receipt to the journal, then compare it with a sale on credit.

A **transaction** is a business event that changes the accounts. A **journal entry** records its date, purpose and effect on each account. The number of postings depends on how many distinct changes we need to explain.

#### Two-account transfers

Start with the owner’s CHF 1,000 deposit. Only two accounts change: Bank and Capital. Because the debit and credit have the same magnitude, `transfer()` can record both from a single positive amount.

<Flow :steps="[['Capital · credit', '−1,000', 'wallet'], ['Bank · debit', '+1,000', 'bank']]" />

<!--@include: ../examples/start.md-->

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

#### Amounts

A payment provider may report a sale in cents, the **minor unit** of the Swiss franc. `transfer()` expects francs. Passing 10,810 cents directly would record CHF 10,810 instead of CHF 108.10. Divide by 100 with `money.amount()` before recording the payment.

<Flow :steps="[['Provider', '10,810 cents', 'coins'], ['Payment', 'CHF 108.10', 'cash']]" />

```python
from ezstorage import money

receipt = money.amount(10810)
print(receipt)  # 108.10
print(money.units(receipt))  # 10810
print(money.decimal("108.10") == receipt)  # True
```

Use a decimal string, `Decimal` or integer so the amount is exact. Binary floating-point numbers cannot represent every decimal fraction exactly. `money.decimal()` rejects floats and booleans. The reverse conversion, `money.units()`, rejects fractions of a cent and values beyond ±9,000,000,000,000,000,000 minor units.

#### Compound journals

Suppose the chair sells for CHF 100 before VAT at a rate of 8.1%. The customer pays CHF 108.10. Crediting the entire payment to Revenue would overstate sales by CHF 8.10 and omit the tax liability.

A **compound journal entry** has more than two postings. Debit Bank for the full receipt and credit Revenue and VAT separately. Each `Posting` pairs an account identifier with its signed amount. The entry balances because CHF 108.10 − CHF 100 − CHF 8.10 = CHF 0.

<TaxSplit account="Bank" :tax="8.10" />

```python
from ezstorage import schemas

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

#### Save the sale

The three postings describe one sale, so they must be recorded together. `Journal` groups them under one date, description and key unique to this ledger. `post()` records the journal in the current transaction and returns an `Entry` with an identifier, the actor who recorded it and the recording time.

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

#### Retry a payment {#idempotent-retries}

Suppose the shop submits a sale but receives no confirmation. A second submission must not double its revenue. **Idempotency** means repeating the same request has the same effect as submitting it once. When the entry already exists, submitting the identical journal with the same key and actor returns that entry.

<Flow :steps="[['Original', 'sale:1043', 'bill'], ['Retry', 'sale:1043', 'bill'], ['Recorded', 'Once', 'check']]" />

```python
retry = await accounting.post(journal)
print(retry.id == entry.id)  # True
print(await accounting.balance(bank))  # 1108.10
```

#### Conflicting receipts

Reusing a key with a different description or actor could hide a second sale. EZstorages rejects the change.

<Flow :steps="[['Same key', 'Edited sale', 'bill'], ['Result', 'Rejected', 'lock']]" />

```python
from ezstorage import exceptions

changed = journal.model_copy(update={"description": "Different sale"})
try:
    await accounting.post(changed)
except exceptions.IdempotencyError:
    print("This key already belongs to a different entry.")
```

`IdempotencyError` is a specific `AccountingError`. Validation and database errors pass through unchanged.

#### Undo a payment {#corrections}

Suppose the sale was recorded by mistake. A **reversal** creates a new entry with the opposite sign on each posting. This removes the effect on Bank, Revenue and VAT while preserving the original entry and its link to the correction.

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

### 3400 Revenues from services

A customer pays CHF 75 for the shop to repair a chair the customer already owns. The shop earns a fee for its work rather than revenue from selling a chair. Assume no VAT in this example.

The repair increases Bank and creates a credit in service revenue. The earlier invoices are still outstanding, so this payment does not reduce the receivable.

```python
repairs = await accounting.create_account(code="3400", name="Repairs", kind="income")
await accounting.transfer(
    debit=bank,
    credit=repairs,
    amount="75.00",
    date=date(2026, 1, 16),
    key="repair:16",
    description="Repair a customer’s chair",
)
print(await accounting.balance(repairs))  # -75.00
```

The negative sign identifies a credit in EZstorages. The service increased income by CHF 75.

### 3600 Other operating income

The workshop sometimes sells scrap timber left after production. If these receipts are incidental to its ordinary work, the shop can show them separately from finished furniture sales.

### 3700 internal production of tangible fixed assets

Suppose employees build a workbench for the shop to use for several years. If CHF 300 of qualifying costs have already been charged to expenses, debit Equipment and credit this account for CHF 300. The shop has created an asset for its own use, not earned cash from a customer.

### 3710 Internal consumption

When the shop uses goods from its own stock, identify what it used and why. For example, chairs taken for an internal event are no longer available for sale. Record the internal use at the applicable value without creating a customer receivable.

### 3800 Reduction in revenues

A discount changes the amount earned. If the shop grants a CHF 10 price reduction on a CHF 100 sale before tax, the customer owes CHF 90 before tax. Keeping the reduction separate lets the owner compare the original price with net sales.

<Flow :steps="[['Sale', '100', 'bill'], ['Discount', '10', 'wallet'], ['Net sales', '90', 'coins']]" operators="−=" />

### 3805 Losses from bad debts, changes in value adjustments on trade receivables

A customer who cannot pay presents a different problem from a discount. The agreed price still stands, but the shop may collect less. If only CHF 90 of a CHF 100 claim is recoverable, the CHF 10 shortfall reduces the result through a loss or a change in the [receivables adjustment](./assets#trade-receivables).

### 3809 VAT net tax rate

Under the Swiss net tax rate method, a business calculates VAT due using an authorized rate applied to eligible turnover including tax. This differs from extracting the tax shown on an individual invoice. The [invoice calculation](#vat-and-sales-tax) above does not determine the amount payable under this method.

### 3860 Changes in warranty provision

A warranty can oblige the shop to repair chairs after sale. If expected outstanding repair costs increase from CHF 40 to CHF 55 without any claims being settled, the increase in the [provision](./liabilities-and-equity#provisions) is CHF 15. Recording the full CHF 55 again would double-count the opening amount.

### 3900 Changes of inventories of finished goods

To measure production that has not yet been sold, compare closing and opening values at cost. If completed chairs rise from CHF 200 to CHF 260, the CHF 60 increase offsets production costs for goods still held. It does not represent customer sales.

### 3901 Changes of inventories of unfinished goods

Apply the same comparison to work in progress. If unfinished chairs fall from CHF 90 to CHF 30, the change is −CHF 60. When work is completed, its cost leaves unfinished goods and enters finished goods before sale.

### 3940 Changes of inventories of non-invoiced services

For qualifying work not yet invoiced, compare the recorded value at both dates. If CHF 80 of work outstanding at the start is billed and no new unbilled work remains, the change is −CHF 80. Removing the opening amount prevents counting the same work again when invoiced.

<!--@include: ../examples/end.md-->
