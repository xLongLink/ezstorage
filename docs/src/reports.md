# Balances and activity

| Question | Method |
| --- | --- |
| What happened, in order? | [`journal()`](#journal) |
| How much moved through each account? | [`trial_balance()`](#trial-balance) |
| How much is in the bank? | [`balance(bank)`](#one-account) |
| Did we make a profit? | [`income_statement()`](./statements#income-statement) |

## Date ranges

**January activity ≠ January closing balance.**

<svg class="lesson" viewBox="0 0 420 196" role="img" aria-label="A December deposit of 1000 and January rent of 120 give January activity of minus 120 but a closing bank balance of 880.">
  <text x="20" y="30">Dec · deposit</text><text x="208" y="30">Jan · rent</text>
  <text x="20" y="57" class="plus">+1,000</text><text x="208" y="57" class="minus">−120</text>
  <path class="trace" d="M184 14V180"/>
  <rect class="credit-box" x="196" y="76" width="209" height="40" rx="6"/>
  <rect class="debit-box" x="15" y="134" width="390" height="40" rx="6"/>
  <text x="208" y="101">Jan only</text><text x="389" y="101" text-anchor="end">−120</text>
  <text x="29" y="159">Through Jan 31</text><text x="389" y="159" text-anchor="end">+880</text>
</svg>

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

## Journal

```python
entries = await accounting.journal(filters)
for entry in entries:
    print(entry.date, entry.key, entry.description)
    for posting in entry.postings:
        print(posting.account_id, posting.amount)
```

Returns whole entries ordered by accounting date, recorded timestamp, and entry
UUID. Each entry retains its original posting order.

## Trial balance

```python
balances = await accounting.trial_balance(closing)
for balance in balances:
    print(balance.account.code, balance.debit, balance.credit, balance.net)
```

**Net = debit − credit.** Through January 31:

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

## One account

Use `balance()` when you only need one account's net. For the bank example above:

```python
print(await accounting.balance(bank))  # 880.00
```

Pass the same date and cost-center filters as `trial_balance()` to limit the
movements. An account with no matching postings returns `0.00`.

For grouped balance sheets and income statements, see
[financial statements](./statements.md).
