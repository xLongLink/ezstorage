# Closing periods

Closing locks a date range permanently. Review the [financial statements](./statements) and post any closing entries first.

## Lock January

After paying CHF 120 rent, the [example ledger](#open-a-temporary-ledger) shows CHF 880 in the bank. Lock January so a late entry can’t change that report.

<Flow :steps="[['Jan 1–31', 'Locked', 'lock'], ['Feb 1 onward', 'Open', 'date']]" />

```python
await accounting.close_period(date(2026, 1, 1), date(2026, 1, 31))
for period in await accounting.closed_periods():
    print(period.start, period.end)  # 2026-01-01 2026-01-31
```

`close_period()` locks both dates and every day between them. It does not transfer earnings to equity.

## Corrections

Suppose the rent payment was recorded by mistake. Reverse it in February. January’s closing balance stays at CHF 880.

<Flow :steps="[['Jan 31 · Bank', '880', 'lock'], ['Feb 1 · Reversal', '120', 'bill'], ['Bank', '1,000', 'bank']]" operators="+=" />

```python
from ezstorages import schemas

await accounting.reverse(
    payment.id,
    date=date(2026, 2, 1),
    key="undo:rent",
    description="Rent recorded by mistake",
)
through_january = schemas.ReportFilter(end=date(2026, 1, 31))
print(await accounting.balance(bank, through_january))  # 880.00
print(await accounting.balance(bank))  # 1000.00
```

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

<!--@include: ../examples/rent.md-->

<!--@include: ../examples/end.md-->
