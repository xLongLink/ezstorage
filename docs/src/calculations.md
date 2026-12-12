<script setup>
import TaxSplit from '../.vitepress/theme/TaxSplit.vue'
</script>

# Tax, depreciation, and currency

Calculate first. Post only when you're ready.

::: details Inputs and rounding
Use strings, `Decimal` or integers. Money must fit two decimal places and
the ledger's range. Rates can have more digits. Calculations use exact
fractions and round half-cent ties away from zero.
:::

## VAT and sales tax

**20% VAT** on 100.00 → invoice total 120.00.

<TaxSplit account="Receivable" :tax="20" />

```python
from datetime import date
from ezstorages import calculations

exclusive = calculations.calculate_tax("100.00", "0.20")
inclusive = calculations.calculate_tax("120.00", "0.20", inclusive=True)
assert inclusive == exclusive
```

::: details Post the invoice in Python

```python
journal = calculations.taxable_journal(
    date=date(2026, 1, 15),
    key="invoice:1042",
    description="Invoice 1042",
    amount="120.00",
    rate="0.20",
    inclusive=True,
    control_account_id=receivable.id,
    net_account_id=revenue.id,
    tax_account_id=vat_payable.id,
)
entry = await accounting.post(journal)
```

For a credit note, negate the input. For a purchase, use a negative amount
and select payable, expense and recoverable VAT accounts. Use distinct
accounts. Zero tax lines are omitted; zero journals are rejected.
:::

::: details Inclusive vs. exclusive tax formulas

$$
\text{tax} =
\begin{cases}
\operatorname{round}(\text{net}\times r) & \text{exclusive}\\
\operatorname{round}\left(\dfrac{\text{gross}\times r}{1+r}\right) & \text{inclusive}
\end{cases}
$$

Add rounded tax to net, or subtract it from gross. Choose the applicable
rate, exemptions and whether to round per invoice or per line.
:::

## Straight-line depreciation

**110 cost − 10 salvage = 100 to spread over three periods.**

<svg class="lesson" viewBox="0 0 420 202" role="img" aria-label="Book value falls from 110 to 76.67, then 43.34, then 10. The final period absorbs the extra cent.">
  <path d="M18 158H402M18 148H402" class="trace"/>
  <path fill="var(--inflow)" d="M20 48H84V148H20ZM125 81.33H189V148H125ZM230 114.66H294V148H230Z"/>
  <path fill="var(--credit)" d="M20 148H84V158H20ZM125 148H189V158H125ZM230 148H294V158H230ZM335 148H399V158H335Z"/>
  <path class="trace" d="M84 48H125V81M189 81H230V115M294 115H335V148"/>
  <g text-anchor="middle">
    <text x="52" y="37">110.00</text><text x="157" y="70">76.67</text>
    <text x="262" y="104">43.34</text><text x="367" y="137">10.00</text>
    <text x="52" y="184">Cost</text><text x="157" y="184">−33.33</text>
    <text x="262" y="184">−33.33</text><text x="367" y="184">−33.34</text>
  </g>
</svg>

```python
charges = calculations.straight_line_depreciation("110.00", "10.00", 3)
assert tuple(map(str, charges)) == ("33.33", "33.33", "33.34")
```

The last charge absorbs the extra cent.

::: details Post the charges on your own dates

```python
from ezstorages import schemas

for period, (posting_date, charge) in enumerate(
    zip(period_dates, charges, strict=True), start=1
):
    if charge == 0:
        continue
    journal = schemas.Journal(
        date=posting_date,
        key=f"asset:42:depreciation:{period}",
        description=f"Asset 42 depreciation, period {period}",
        postings=(
            schemas.Posting(account_id=depreciation_expense.id, amount=charge),
            schemas.Posting(
                account_id=accumulated_depreciation.id, amount=charge.copy_negate()
            ),
        ),
    )
    await accounting.post(journal)
```

Use `0 <= salvage <= cost` and one date per period. Regular charges are
`(cost − salvage) / periods`, rounded and capped at the remaining amount.
Skip zero charges if the asset reaches salvage value early.
:::

## Foreign currency

<svg class="lesson" viewBox="0 0 420 104" role="img" aria-label="100 euros multiplied by 1.085 dollars per euro equals 108.50 US dollars.">
  <g text-anchor="middle">
    <text x="77" y="35">Source</text><text x="343" y="35">Ledger</text>
    <text x="77" y="69" class="minus">EUR 100.00</text><text x="343" y="69" class="plus">USD 108.50</text>
    <text x="210" y="46">× 1.085</text>
    <path d="M146 62H274M264 54L274 62 264 70" stroke="currentColor" fill="none" stroke-width="2"/>
  </g>
</svg>

Keep both amounts. Balance the journal in **USD**.

```python
from decimal import Decimal

assert calculations.convert_currency("100.00", "1.085") == Decimal("108.50")
```

::: details Post a foreign invoice and handle rate changes

```python
foreign = calculations.foreign_posting(
    account_id=euro_receivable.id, foreign_amount="100.00", currency="EUR", rate="1.085"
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
```

Supply a positive, finite rate in ledger units per source unit. Neither
amount may be zero after conversion. Store the rate, date and source yourself.
If the settlement rate changes, post the difference to an FX gain/loss account.
:::

## Reference designs

- [Python Accounting `LineItem`](https://github.com/ekmungai/python-accounting/blob/main/python_accounting/models/line_item.py)
  separates the tax account and the inclusive-tax flag from the line amount.
- [Beancount conversion](https://github.com/beancount/beancount/blob/master/beancount/core/convert.py)
  distinguishes original units from the converted weight used to balance.
  Here, rates are mandatory inputs rather than inferred from a price map.

These references informed the interface; the helpers do not depend on them.
