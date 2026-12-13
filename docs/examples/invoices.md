### VAT and sales tax

For a new sale, assume an illustrative 20% rate. The **gross amount** includes tax: CHF 100 × 1.20 = CHF 120.

<TaxSplit account="Receivable" :tax="20" />

```python
from ezstorage import calculations

sale = calculations.calculate_tax("100.00", "0.20")
print(sale.tax, sale.gross)  # 20.00 120.00
```

<strong id="post-a-tax-inclusive-invoice">Payment later.</strong> Debit a **receivable**, the right to collect CHF 120, instead of Bank.

The price already includes VAT. With `inclusive=True`, the calculation divides CHF 120 by 1.20 to recover the price before tax.

::: details Python: Post the tax-inclusive invoice

```python
from datetime import date
from ezstorage import calculations, schemas

receivable = accounting.create_account(
    code="receivable", name="Receivable", kind="asset"
)

split = calculations.calculate_tax("120.00", "0.20", inclusive=True)
journal = schemas.Journal(
    date=date(2026, 1, 15),
    key="invoice:1042",
    description="Invoice 1042",
    postings=(
        schemas.Posting(account_id=receivable.id, amount=split.gross),
        schemas.Posting(account_id=revenue.id, amount=split.net.copy_negate()),
        schemas.Posting(account_id=vat.id, amount=split.tax.copy_negate()),
    ),
)
accounting.post(journal)
print(accounting.balance(receivable))  # 120.00
```
:::

The shop chooses the tax rate and accounts. Omit any zero tax line. For a return, a **credit note** reduces the amount due. Calculate the split on a negative amount to offset the corresponding revenue and tax.

### Foreign currency

A second customer owes EUR 100. Keep the original amount, but balance the entry in Swiss francs, the ledger’s **base currency**.

<Equation :terms="[['EUR', '100'], ['CHF per EUR', '1.085'], ['CHF', '108.50']]" operators="×=" />

```python
from ezstorage import calculations

print(calculations.convert_currency("100.00", "1.085"))  # 108.50
```

`foreign_posting()` retains the euros. Credit revenue for the opposite franc amount, so both postings use the same conversion.

::: details Python: Post the euro invoice

```python
from datetime import date
from ezstorage import calculations, schemas

foreign = calculations.foreign_posting(
    account_id=receivable.id, foreign_amount="100.00", currency="EUR", rate="1.085"
)
journal = schemas.Journal(
    date=date(2026, 1, 15),
    key="invoice:eur:1042",
    description="EUR invoice",
    postings=(
        foreign,
        schemas.Posting(account_id=revenue.id, amount=foreign.amount.copy_negate()),
    ),
)
accounting.post(journal)
print(accounting.balance(receivable))  # 228.50
```
:::

Receivables total CHF 120 + CHF 108.50 = **CHF 228.50**. If payment of EUR 100 later yields CHF 110, clear CHF 108.50 and record the CHF 1.50 exchange gain. A receipt below CHF 108.50 produces a loss.
