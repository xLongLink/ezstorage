<script setup>
import TaxSplit from '../.vitepress/theme/TaxSplit.vue'
</script>

# Net proceeds from sales of goods and services

How much of a customer’s payment has the shop earned?

**Net sales** are sales less returns and discounts. Exclude value added tax (VAT): the shop collects it for the tax authority.

<Concept src="/sales.webp" alt="A customer pays for a chair. The counter shows a large share of the payment beside a chair symbol and a smaller share beside a government building symbol.">
  Of the CHF 108.10 the customer pays, CHF 100 is <strong>net sales</strong>. The other CHF 8.10 is <strong>VAT owed</strong> to the tax authority.
</Concept>

## Accounts in this class

- **3000 Revenues from sales of products (manufacturing)** — The shop makes the chair. Timber is a [raw material](./cost-of-materials#raw-materials), not a sales discount.
- **3200 Revenues from sales of goods (trade)** — The shop buys a finished chair for resale.

A **transaction** changes the accounts. Its **journal entry** records the date, purpose and amount posted to each account.

Start with the owner’s CHF 1,000 deposit. `transfer()` creates equal debit and credit postings from one positive amount.

<Equation :terms="[['Bank', '+1,000'], ['Capital', '−1,000'], ['Sum', '0']]" operators="+=" />

<!--@include: ../examples/start.md-->

::: details Python: Record the initial deposit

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
:::

A payment provider reports the sale in cents. Convert to francs before posting: 100 cents make one franc.

<Equation :terms="[['Cents', '10,810'], ['Per franc', '100'], ['CHF', '108.10']]" operators="÷=" />

```python
from ezstorage import money

receipt = money.amount(10810)
print(receipt)  # 108.10
print(money.units(receipt))  # 10810
print(money.decimal("108.10") == receipt)  # True
```

Use decimal strings, `Decimal` or integers for exact amounts. `money.decimal()` rejects floats and booleans. `money.units()` rejects fractional cents and amounts beyond ±9,000,000,000,000,000,000 minor units.

<strong id="compound-journals">Compound entries</strong> have more than two postings. At 8.1% VAT on CHF 100, debit Bank for the full receipt and credit Revenue and VAT separately.

Each `Posting` pairs an account ID with a signed amount. The three amounts must sum to zero.

<TaxSplit account="Bank" :tax="8.10" />

::: details Python: Build the three postings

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
:::

`post()` records the lines together and returns an `Entry` with an ID, actor and timestamp. Bank rises to CHF 1,108.10.

::: details Python: Post the sale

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
:::

`Journal` accepts 2–10,000 postings, a unique ledger key (1–255 characters) and a description (1–4,000 characters). Schemas are immutable and reject unknown fields.

<strong id="idempotent-retries">Lost confirmation?</strong> Resubmit the identical journal with the same key and actor. **Idempotency** means the retry returns the original entry without recording another sale.

<Equation :terms="[['First post', '1'], ['Retry', '0'], ['Entries', '1']]" operators="+=" />

```python
retry = await accounting.post(journal)
print(retry.id == entry.id)  # True
print(await accounting.balance(bank))  # 1108.10
```

Changing the description or actor while reusing the key causes a conflict.

::: details Python: Check a conflicting retry

```python
from ezstorage import exceptions

changed = journal.model_copy(update={"description": "Different sale"})
try:
    await accounting.post(changed)
except exceptions.IdempotencyError:
    print("This key already belongs to a different entry.")
```
:::

`IdempotencyError` is an `AccountingError`. Validation and database errors pass through unchanged.

<strong id="corrections">Reversal.</strong> If the sale was a mistake, offset every posting with its opposite. Use a new key and an [open date](./accounts#corrections). The original entry remains linked to the correction.

<Equation :terms="[['Bank', '1,108.10'], ['Reversed', '108.10'], ['Bank', '1,000.00']]" operators="−=" />

::: details Python: Reverse the sale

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
:::

<!--@include: ../examples/invoices.md-->

- **3400 Revenues from services** — The customer pays CHF 75 for a repair. Assume no VAT.

Debit Bank and credit service income. The customer paid for new work, so the earlier invoices remain outstanding.

::: details Python: Record the repair fee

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
:::

The −75.00 credit means income increased by CHF 75.

- **3600 Other operating income** — Incidental receipts, such as selling scrap timber.
- **3700 internal production of tangible fixed assets** — For a workshop-built bench, debit Equipment and credit 3700 for CHF 300 of qualifying costs already expensed. No customer pays cash.
- **3710 Internal consumption** — Goods taken from stock for the shop’s own use create no customer receivable.
- **3800 Reduction in revenues** — A discount reduces the agreed price before tax.

<Equation :terms="[['Sale', '100'], ['Discount', '10'], ['Net sales', '90']]" operators="−=" />

- **3805 Losses from bad debts, changes in value adjustments on trade receivables** — If only CHF 90 of a CHF 100 invoice is collectible, the CHF 10 shortfall is a loss or a [receivables adjustment](./assets#trade-receivables), not a discount.
- **3809 VAT net tax rate** — The Swiss net tax rate method applies an authorized rate to eligible tax-inclusive turnover. The [invoice split](#vat-and-sales-tax) does not calculate this liability.
- **3860 Changes in warranty provision** — If expected repairs rise from CHF 40 to CHF 55 with no claims settled, increase the [provision](./liabilities-and-equity#provisions) by CHF 15.
- **3900 Changes of inventories of finished goods** — Completed chairs at cost: CHF 200 → 260. The CHF 60 increase offsets production costs, not customer sales.
- **3901 Changes of inventories of unfinished goods** — Work in progress: CHF 90 → 30. The CHF 60 decrease can represent chairs transferred to finished goods.
- **3940 Changes of inventories of non-invoiced services** — If all CHF 80 of opening work is billed and none remains, the −CHF 80 change prevents double counting.

<!--@include: ../examples/end.md-->
