# Exact amounts

## Major and minor units

The euro is the **major unit** and the cent is its **minor unit**. One euro equals 100 cents. Your application chooses the currency and unit. EZstorages stores integers without a currency code.

Suppose a customer pays a deposit and a separate processing fee. Multiply each euro amount by 100 before posting it.

| Payment | Euros | Cents |
| --- | ---: | ---: |
| Deposit | 75.00 | 7,500 |
| Fee | 0.25 | 25 |
| **Total paid** | **75.25** | **7,525** |

Pass `7525` for the total. The [API](./api#journal-requirements) requires an integer, so it rejects `7525.0`.

## Foreign amounts

Convert receipts to the ledger’s **base currency** before posting. At EUR 1.085 per USD, USD 100 equals EUR 108.50. Post `10850` cents.

Your application handles rounding and retains the original amount, currency and exchange rate.
