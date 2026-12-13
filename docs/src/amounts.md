<SectionIntro>

# Exact amounts

Convert currency amounts to whole minor units so that every cent is accounted for.

</SectionIntro>

Use decimal strings, integers or `Decimal`. EZstorages rejects floats because binary floating-point cannot represent many decimal fractions exactly.

## Major and minor units

EZstorages supports two-decimal currencies. For euros, the **major unit** is the euro and the **minor unit** is the cent. EUR 75.25 equals 7,525 cents.

<Principle kind="amounts" />

`money.decimal()` parses an exact number without rounding. `money.units()` converts it to integer minor units and rejects fractional minor units. `money.amount()` converts minor units back to a decimal amount.

<CodeExample>

```python
from ezstorage import money

amount = money.decimal("75.25")
print(money.units(amount))
print(money.amount(7525))
```

<template #console>

```text
7525
75.25
```

</template>
</CodeExample>

Posting inputs are never silently rounded. A single posting is limited to ±9,000,000,000,000,000,000 minor units. Zero postings, booleans and non-finite values are rejected.

## Explicit calculations

Calculation helpers round half up to the nearest minor unit, regardless of the host’s decimal precision. They do not create entries.

- **Tax:** Assume EUR 120 includes 20% tax. The net is `120 ÷ 1.20 = 100`, leaving EUR 20 in tax.
- **Depreciation:** An asset costs EUR 110 and will retain EUR 10 in value. Spread `110 − 10 = 100` over three periods. Each receives EUR 33.33, with one cent left over.

<CodeExample>

```python
from ezstorage import calculations

split = calculations.calculate_tax("120.00", "0.20", inclusive=True)
print(split.net, split.tax, split.gross)

charges = calculations.straight_line_depreciation("110.00", "10.00", 3)
print(*charges)
```

<template #console>

```text
100.00 20.00 120.00
33.33 33.33 33.34
```

</template>
</CodeExample>

The final period receives the extra cent, so the three charges total exactly EUR 100.

## Foreign amounts

The **base currency** is the currency in which entries balance. A foreign posting retains its source currency and signed source amount alongside its converted base amount.

With EUR as the base currency and a rate of EUR 1.085 per USD, USD 100 converts to `100 × 1.085 = 108.50` euros.

<CodeExample>

```python
from uuid import uuid4
from ezstorage import calculations

posting = calculations.foreign_posting(
    account_id=uuid4(),
    foreign_amount="100.00",
    currency="USD",
    rate="1.085",
)
print(posting.foreign_amount, posting.currency, posting.amount)
```

<template #console>

```text
100.00 USD 108.50
```

</template>
</CodeExample>

The example uses a placeholder UUID. To record the posting, use an account ID from the selected database. The host supplies the rate and any exchange gain or loss.

The source currency must differ from the configured base currency. Both amounts must be nonzero, use two decimals and have the same sign.
