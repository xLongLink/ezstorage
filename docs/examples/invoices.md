#### VAT and sales tax

The previous sale specified each amount separately. When a price and tax rate are known, the shop can calculate the split. For this exercise, use an illustrative rate of 20% and a price of CHF 100 before tax. The tax is CHF 100 × 0.20 = CHF 20, so the **gross amount** the customer owes is CHF 120.

<TaxSplit account="Receivable" :tax="20" />

```python
from ezstorage import calculations

sale = calculations.calculate_tax("100.00", "0.20")
print(sale.tax, sale.gross)  # 20.00 120.00
```

##### Post a tax-inclusive invoice

This time the customer will pay later. The shop has earned the revenue, but it has not received cash. Instead of debiting Bank, debit a **receivable**, an asset representing the shop’s right to collect the amount due.

The invoice total already includes tax. At 20%, the total is 1.20 times the price before tax. Dividing CHF 120 by 1.20 recovers CHF 100 of revenue. The remaining CHF 20 is VAT. Set `inclusive=True` so `taxable_journal()` extracts the tax rather than adding it again.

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

If the customer returns the chair, the shop can issue a **credit note** to reduce the amount due. Pass a negative amount to reverse the corresponding shares of revenue and tax.

#### Foreign currency

A second customer owes EUR 100. The shop needs the euro amount to collect payment and the equivalent in Swiss francs to combine this invoice with the first. The Swiss franc is the ledger’s **base currency**, the unit in which all postings must balance.

The exchange rate here is CHF 1.085 per euro. Multiplying EUR 100 by CHF 1.085 per euro gives CHF 108.50.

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

##### Post a foreign invoice

`foreign_posting()` retains the original euro amount and calculates the debit in francs. Use the opposite of that franc amount for the revenue credit so both sides use the same conversion.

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

The two invoices now total CHF 120 + CHF 108.50 = CHF 228.50. If the second customer’s EUR 100 converts to CHF 110 on payment, the shop receives CHF 1.50 more than it recorded. Clear the CHF 108.50 receivable and record the CHF 1.50 difference as an exchange gain. A smaller receipt would produce an exchange loss.
