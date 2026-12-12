# Tax, depreciation, and currency

`ezstorage.calculations` contains pure helpers: no database access, rate
lookups, clock, or automatic posting. Inputs accept decimal strings, `Decimal`,
or integers, never floats or booleans. Money must already fit two decimal
places and the ledger's supported range. Rates may have additional places.

Calculations use exact rational arithmetic, then round half-up to cents:
ties round away from zero. They do not depend on the host's Decimal context.
These helpers use two-decimal accounting, not currency-specific minor units.

## VAT and sales tax

Rates are fractions: `"0.20"` means 20%, not `"20"`.

```python
from datetime import date
from ezstorage import calculations

exclusive = calculations.calculate_tax("100.00", "0.20")
# TaxAmounts(net=Decimal('100.00'), tax=Decimal('20.00'), gross=Decimal('120.00'))
inclusive = calculations.calculate_tax("120.00", "0.20", inclusive=True)
assert inclusive == exclusive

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

For a tax rate $r$, calculate the tax once, rounding to cents:

$$
\text{tax} =
\begin{cases}
\operatorname{round}(\text{net}\times r) & \text{exclusive}\\
\operatorname{round}\left(\dfrac{\text{gross}\times r}{1+r}\right) & \text{inclusive}
\end{cases}
$$

Add tax to net for an exclusive price. For an inclusive price, subtract tax
from gross to preserve the supplied gross exactly.

The journal debits gross to the control account and credits net and tax to
their separate accounts. Negative input reverses all signs for a credit note.
A zero tax line is omitted. Zero-value journals and overlapping account roles
are rejected. For a purchase, pass a negative net or gross amount with payable
as control, expense as net, and recoverable VAT as tax.

The caller selects the applicable rate, tax accounts, exemption treatment,
and line-versus-invoice rounding policy. This is a single-rate arithmetic
helper, not a jurisdiction-specific tax engine or a tax return.

## Straight-line depreciation

`straight_line_depreciation(cost, salvage, periods)` returns one charge for
each equal period. Dates and useful-life policy belong to the caller.

```python
from ezstorage import schemas

charges = calculations.straight_line_depreciation("110.00", "10.00", 3)
assert tuple(map(str, charges)) == ("33.33", "33.33", "33.34")

for period, (posting_date, charge) in enumerate(zip(period_dates, charges, strict=True), start=1):
    if charge == 0:
        continue
    journal = schemas.Journal(
        date=posting_date,
        key=f"asset:42:depreciation:{period}",
        description=f"Asset 42 depreciation, period {period}",
        postings=(
            schemas.Posting(account_id=depreciation_expense.id, amount=charge),
            schemas.Posting(account_id=accumulated_depreciation.id, amount=charge.copy_negate()),
        ),
    )
    await accounting.post(journal)
```

The unrounded charge is `(cost − salvage) / periods`. Each regular charge is
rounded to cents and capped at the remaining depreciable amount. The final
period absorbs the remainder. Charges never become negative, and their sum
is exactly `cost − salvage`. A tiny asset can finish early and have zero
charges in later periods; skip those when posting.

Cost and salvage must satisfy `0 <= salvage <= cost`; periods must be a
positive integer. No partial-period convention, impairment, disposal, or
revaluation is inferred. `period_dates` must contain one date per period.

## Foreign currency

`convert_currency(amount, rate)` multiplies by an explicit
**target-currency units per source-currency unit** rate.
For example, 1 EUR = 1.085 USD:

```python
from decimal import Decimal

assert calculations.convert_currency("100.00", "1.085") == Decimal("108.50")

foreign = calculations.foreign_posting(account_id=euro_receivable.id, foreign_amount="100.00", currency="EUR", rate="1.085")
journal = schemas.Journal(
    date=date(2026, 1, 15),
    key="invoice:eur:1042",
    description="EUR invoice",
    postings=(foreign, schemas.Posting(account_id=revenue.id, amount=foreign.amount.copy_negate())),
)
await accounting.post(journal)
```

This example assumes a USD-base ledger. The foreign posting stores
`foreign_amount=100.00`, `currency="EUR"`, and signed base `amount=108.50`.
Only base amounts balance the journal. The helper rejects a zero original
amount or a conversion that rounds to zero. Negative foreign amounts produce
negative base amounts.

Rates must be finite and strictly positive; none are fetched or inverted.
The caller must supply the correct direction and retain the rate's source,
effective date, and audit evidence. The posting stores original and converted
amounts, not the supplied rate. For settlement at a changed rate, explicitly
post the base difference to an exchange gain/loss account. No revaluation,
realized-gain calculation, or rounding balancing line is generated.

## Reference designs

- [Python Accounting `LineItem`](https://github.com/ekmungai/python-accounting/blob/main/python_accounting/models/line_item.py)
  separates the tax account and the inclusive-tax flag from the line amount.
- [Beancount conversion](https://github.com/beancount/beancount/blob/master/beancount/core/convert.py)
  distinguishes original units from the converted weight used to balance.
  Here, rates are mandatory inputs rather than inferred from a price map.

These references informed the interface; the helpers do not depend on them.
