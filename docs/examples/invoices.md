## VAT and sales tax

A shop sells a chair for CHF 100 before tax. With 20% VAT, the customer owes CHF 120. The shop keeps CHF 100 as revenue.

<TaxSplit account="Receivable" :tax="20" />

```python
from ezstorages import calculations

sale = calculations.calculate_tax("100.00", "0.20")
print(sale.tax, sale.gross)  # 20.00 120.00
```

### Post a tax-inclusive invoice

The customer will pay later. Use a receivable to track what they owe. `taxable_journal()` splits the invoice between the Revenue and VAT accounts created for the cash sale.

<Flow :steps="[['Invoice', '120.00', 'bill'], ['VAT', '20.00', 'coins'], ['Revenue', '100.00', 'book']]" operators="−=" />

```python
receivable = await accounting.create_account(
    code="receivable", name="Receivable", kind="asset"
)

journal = calculations.taxable_journal(
    date=date(2026, 1, 15),
    key="invoice:1042",
    description="Invoice 1042",
    amount="120.00",
    rate="0.20",
    inclusive=True,
    control_account_id=receivable.id,
    net_account_id=revenue.id,
    tax_account_id=vat.id,
)
await accounting.post(journal)
print(await accounting.balance(receivable))  # 120.00
```

Use a negative amount for a credit note.

At 20%, tax is $100 \times 0.20 = 20$ before VAT or $120 \times 0.20 / 1.20 = 20$ when VAT is included.

## Foreign currency

A customer owes EUR 100. At CHF 1.085 per euro, the invoice is worth CHF 108.50 in your books.

<svg class="lesson" viewBox="0 0 420 104" role="img" aria-label="100 euros multiplied by 1.085 francs per euro equals 108.50 Swiss francs.">
  <g text-anchor="middle">
    <text x="77" y="35">Source</text><text x="343" y="35">Ledger</text>
    <text x="77" y="69" class="minus">EUR 100.00</text><text x="343" y="69" class="plus">CHF 108.50</text>
    <text x="210" y="46">× 1.085</text>
    <path d="M146 62H274M264 54L274 62 264 70" stroke="currentColor" fill="none" stroke-width="2"/>
  </g>
</svg>

```python
print(calculations.convert_currency("100.00", "1.085"))  # 108.50
```

### Post a foreign invoice

Keep the euro amount. Balance both sides in francs.

<Flow :steps="[['Receivable', '+108.50', 'bill'], ['Revenue', '−108.50', 'cash']]" operators="+" />

```python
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
await accounting.post(journal)
print(await accounting.balance(receivable))  # 228.50
```

Together the two invoices total CHF 120 + CHF 108.50 = CHF 228.50. If the settlement rate changes, post the difference as an exchange gain or loss.
