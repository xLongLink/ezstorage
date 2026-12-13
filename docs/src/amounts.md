<SectionIntro>

# Exact amounts

Convert currency amounts to whole minor units so that every cent is accounted for.

</SectionIntro>

After [choosing the books and accounts](./books), choose how amounts enter the engine. Binary floating-point values cannot represent many decimal fractions exactly. Use decimal strings, integers or `Decimal`; do not supply floats.

## Major and minor units

A **major unit** is one currency unit, such as one euro. A **minor unit** is one hundredth in the engine’s supported two-decimal model. EUR 75.25 equals 7,525 minor units:

<Principle kind="amounts" />

`money.decimal()` parses an exact number without rounding. `money.units()` converts it to integer minor units and rejects fractional minor units. `money.amount()` converts minor units back to a decimal amount.

<CodeExample>

```python
from decimal import Decimal
from ezstorage import money

amount = money.decimal("75.25")
print(amount == Decimal("75.25"))
print(money.units(amount))
print(money.amount(7525))

for invalid in (75.25, "0.001"):
    try:
        money.units(invalid)
    except ValueError:
        print("Rejected")
```

<template #console>

```text
True
7525
75.25
Rejected
Rejected
```

</template>
</CodeExample>

Posting inputs are never silently rounded. A single posting is limited to ±9,000,000,000,000,000,000 minor units. Zero postings, booleans and non-finite values are rejected.

## Explicit calculations

Calculations may need a rounding rule even when inputs are exact. The calculation helpers use half-up rounding to minor units, independently of the host’s decimal precision. The host decides which rule and inputs apply; these helpers do not create entries.

For example, an amount of 120 includes an illustrative 20% tax. The net is `120 ÷ 1.20 = 100`, leaving tax of `120 − 100 = 20`. The rate is supplied by the host, not looked up by the engine.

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

The allocation distributes `110 − 10 = 100` across three periods. The last period receives the remaining minor unit. Choosing the periods, residual value and tax treatment remains a host decision.

## Foreign amounts

The **base currency** is the currency in which entries balance. A foreign posting retains its source currency and signed source amount alongside its converted base amount.

Assume the base currency is EUR. At an explicit rate of EUR 1.085 per source unit, 100 source units become EUR 108.50:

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

This constructs a value only; a real posting must reference an account in the selected database. The host supplies the rate and any exchange gain or loss. Both source and base amounts use two decimals, must be nonzero and must have the same sign. Foreign postings require a configured base currency different from the source currency.

Next, use these amounts in [balanced postings](./postings).
