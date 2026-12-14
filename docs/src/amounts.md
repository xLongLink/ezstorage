# Exact amounts

To compare amounts or check that debits equal credits, express them in the same currency and unit.

## Major and minor units

The euro is the **major unit** and the cent is its **minor unit**. One euro equals 100 cents.

| Payment | Euros | Cents |
| --- | ---: | ---: |
| Deposit | 75.00 | 7,500 |
| Fee | 0.25 | 25 |
| **Total paid** | **75.25** | **7,525** |

## Foreign amounts

The **base currency** is the currency in which the books balance. Suppose you keep your books in euros and receive USD 100.

```mermaid
flowchart LR
    payment("Received<br/>USD 100") -->|"× EUR 1.085 per USD"| books("Record<br/>EUR 108.50"):::output
```

Keep the original amount, currency and exchange rate with the transaction. If conversion produces a fraction of a cent, apply your rounding policy before recording the entry.
