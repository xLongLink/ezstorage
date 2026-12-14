# Exact amounts

## Major and minor units

The euro is the **major unit** and the cent is its **minor unit**. One euro equals 100 cents. Your application chooses the currency and unit. EZstorages stores integers without a currency code.

Suppose a customer pays a deposit and a separate processing fee. Multiply each euro amount by 100 before posting it.

| Payment | Euros | Cents |
| --- | ---: | ---: |
| Deposit | 75.00 | 7,500 |
| Fee | 0.25 | 25 |
| **Total paid** | **75.25** | **7,525** |

```python
deposit = 75 * 100
fee = 25
print(deposit + fee)  # 7525
```

The [API](./api#journal-requirements) requires an integer, so it rejects `7525.0`.

## Foreign amounts

Convert receipts to the ledger’s **base currency** before posting. At EUR 1.085 per USD, USD 100 equals EUR 108.50. Post `10850` cents.

Your application handles rounding and retains the original amount, currency and exchange rate.

```python
from decimal import Decimal, ROUND_HALF_UP

euros = Decimal("100") * Decimal("1.085")
cents = (euros * 100).to_integral_value(rounding=ROUND_HALF_UP)
print(int(cents))  # 10850
```
