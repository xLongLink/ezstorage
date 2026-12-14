# Exact amounts

Use decimal strings, integers or `Decimal`. EZstorages rejects floats because binary floating-point cannot represent many decimal fractions exactly.

## Major and minor units

EZstorages supports two-decimal currencies. For euros, the **major unit** is the euro and the **minor unit** is the cent. EUR 75.25 equals 7,525 cents.

<AccountingPrinciple kind="amounts" />

`money.decimal()` parses an exact number without rounding. `money.units()` converts it to integer minor units and rejects fractional minor units. `money.amount()` converts minor units back to a decimal amount.

```python
from ezstorages import money

amount = money.decimal("75.25")
print(money.units(amount))
print(money.amount(7525))
```

Posting inputs are never silently rounded. A single posting is limited to ±9,000,000,000,000,000,000 minor units. Zero postings, booleans and non-finite values are rejected.

## Foreign amounts

The **base currency** is the currency in which entries balance. A foreign posting retains its source currency and signed source amount alongside its converted base amount.

With EUR as the base currency and a rate of EUR 1.085 per USD, USD 100 converts to `100 × 1.085 = 108.50` euros.

```python
from uuid import uuid4
from ezstorages import schemas

posting = schemas.Posting(
    account_id=uuid4(),
    amount="108.50",
    foreign_amount="100.00",
    currency="USD",
)
print(posting.foreign_amount, posting.currency, posting.amount)
```

This prints `100.00 USD 108.50`. The host calculates the base amount before posting. To record the posting, replace the placeholder UUID with an account ID from the selected database.

The source currency must differ from the configured base currency. Both amounts must be nonzero, use two decimals and have the same sign.
