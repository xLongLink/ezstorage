# Exact amounts

EZstorages accepts and returns integer counts of minor units. The host chooses one currency and unit for the books and uses them consistently across all entries and reports.

## Major and minor units

For euros, the **major unit** is the euro and the **minor unit** is the cent. Each euro contains 100 cents, so EUR 75.25 is `75.25 × 100 = 7,525` cents. Pass `7525`, not `75.25` or `"7525"`.

A posting must be a nonzero integer between −9,000,000,000,000,000,000 and 9,000,000,000,000,000,000 minor units, inclusive. The engine rejects booleans, strings, floats and `Decimal` values. Report totals can exceed the limit for an individual posting.

When a tax or currency conversion produces a fraction of a cent, the host applies its rounding policy before posting. The host also formats report totals for display.

## Foreign amounts

The **base currency** is the currency in which entries balance. The host chooses one base currency for the books and retains the source amount, currency and exchange rate in its own records.

With EUR as the base currency and a rate of EUR 1.085 per USD, USD 100 converts to `100 × 1.085 = 108.50` euros.

```python
from ezstorages import schemas

posting = schemas.Posting(
    account="bank",
    amount=10_850,
)
print(posting.amount)
```

This prints `10850`. EZstorages records 10,850 cents when the host submits the balanced journal.
