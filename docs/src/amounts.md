# Exact amounts

Use decimal strings, integers or `Decimal`. EZstorages rejects floats because binary floating-point cannot represent many decimal fractions exactly.

## Major and minor units

EZstorages supports two-decimal currencies. For euros, the **major unit** is the euro and the **minor unit** is the cent. EUR 75.25 equals 7,525 cents.

```mermaid
flowchart LR
    amount("EUR 75.25<br/>Decimal string") -->|× 100| units("7525 cents<br/>Integer"):::output
```

`money.decimal()` parses an exact number without rounding. `money.units()` converts it to integer minor units and rejects fractional minor units. `money.amount()` converts minor units back to a decimal amount.

```python
from ezstorages import money

amount = money.decimal("75.25")
print(money.units(amount))
print(money.amount(7525))
```

For example, EZstorages rejects `"0.001"` EUR because it represents one tenth of a cent. A single posting is limited to ±9,000,000,000,000,000,000 minor units. Zero postings, booleans and non-finite values are rejected.

## Foreign amounts

The **base currency** is the currency in which entries balance. A foreign posting retains its source currency and signed source amount alongside its converted base amount.

With EUR as the base currency and a rate of EUR 1.085 per USD, USD 100 converts to `100 × 1.085 = 108.50` euros.

```python
from ezstorages import schemas

posting = schemas.Posting(
    account="bank",
    amount="108.50",
    foreign_amount="100.00",
    currency="USD",
)
print(posting.foreign_amount, posting.currency, posting.amount)
```

This prints `100.00 USD 108.50`. The host calculates the base amount before posting.

The host chooses one base currency for the database and checks that the source currency differs from it. EZstorages checks that both amounts are nonzero, represent whole minor units and have the same sign.
