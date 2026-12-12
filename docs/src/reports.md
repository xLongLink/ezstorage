# Balances and activity

## One account

**CHF 1,000 deposited − CHF 120 rent = CHF 880 left.**

```python
print(await accounting.balance(bank))  # 880.00
```

## Date ranges

<svg class="lesson" viewBox="0 0 420 196" role="img" aria-label="A December deposit of 1000 and January rent of 120 give January activity of minus 120 but a closing bank balance of 880.">
  <text x="20" y="30">Dec · deposit</text><text x="208" y="30">Jan · rent</text>
  <text x="20" y="57" class="plus">+1,000</text><text x="208" y="57" class="minus">−120</text>
  <path class="trace" d="M184 14V180"/>
  <rect class="credit-box" x="196" y="76" width="209" height="40" rx="6"/>
  <rect class="debit-box" x="15" y="134" width="390" height="40" rx="6"/>
  <text x="208" y="101">Jan only</text><text x="389" y="101" text-anchor="end">−120</text>
  <text x="29" y="159">Through Jan 31</text><text x="389" y="159" text-anchor="end">+880</text>
</svg>

::: details Filter by date in Python

```python
from datetime import date
from ezstorages import schemas

filters = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
closing = schemas.ReportFilter(end=filters.end)

print(await accounting.balance(bank, filters))  # -120.00
print(await accounting.balance(bank, closing))  # 880.00
```

Both dates are inclusive. Omit `start` to include earlier entries.
Omit both dates for all history. Filters use the accounting date.
:::

## Journal

List transactions in date order:

```python
entries = await accounting.journal()
```

## Trial balance

```python
balances = await accounting.trial_balance()
```

**Net = debit − credit.**

| Account | Debit | Credit | Net |
| --- | ---: | ---: | ---: |
| 1000 Bank | 1000.00 | 120.00 | 880.00 |
| 3000 Capital | 0.00 | 1000.00 | -1000.00 |
| Rent expense | 120.00 | 0.00 | 120.00 |

::: details Why do the nets sum to zero?
Every complete entry balances: $880 - 1{,}000 + 120 = 0$.
Capital's negative net is a credit, not a loss.

Rows include inactive accounts in code order. [Cost-center filters](./ledger#cost-centers)
can exclude individual postings, so a filtered total may differ from zero.
:::

::: details Print each account’s balance

```python
for balance in balances:
    print(balance.account.code, balance.net)
```
:::
