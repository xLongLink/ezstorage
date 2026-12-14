---
sketchTables: true
---

# Balances and reports

## Movement and closing balance

**Movement** is the net change during a period. Add it to the opening balance to find the **closing balance**.

The [transfer and settlement](./postings) took place on 2–3 January 2026. The previous day’s deposit is opening cash, not movement during those two days.

| Cash (EUR) | Opening | 2 Jan transfer | 3 Jan refund | Closing |
| --- | ---: | ---: | ---: | ---: |
| Bank | 75.00 | −10.00 | −60.00 | 5.00 |
| Reserve | 0.00 | +10.00 | — | 10.00 |
| === | === | === | === | === |
| **Total** | **75.00** | **0.00** | **−60.00** | **15.00** |

Use the same `ledger` and `bank` as in [Journal entries](./postings). End the report on 3 January to exclude the February reversal.

```python
end = date(2026, 1, 3)
print(bank.balance(end=date(2026, 1, 1)))             # 7500
print(bank.balance(start=date(2026, 1, 2), end=end))  # -7000
print(bank.balance(end=end))                          # 500
```

Bank fell by EUR 70, but only the EUR 60 refund left the business.

## Read the trial balance

A **trial balance** checks that total debits equal total credits. [`trial_balance()`](./api#reports) adds each side separately and calculates `net = debit − credit`.

```python
rows = ledger.trial_balance(end=end)
for row in rows:
    print(row.account, row.debit, row.credit, row.net)
```

Through 3 January, in cents:

| `account` | `debit` | `credit` | `net` |
| --- | ---: | ---: | ---: |
| `bank` | 7,500 | 7,000 | 500 |
| `deposits` | 7,500 | 7,500 | 0 |
| `fees` | 0 | 1,500 | −1,500 |
| `reserve` | 1,000 | 0 | 1,000 |
| === | === | === | === |
| **Total** | **16,000** | **16,000** | **0** |

Bank has a debit balance of EUR 5. Deposits has a zero balance because the settlement cleared the liability. Equal totals cannot reveal a [balanced entry recorded in error](./postings#reverse-an-entry).
