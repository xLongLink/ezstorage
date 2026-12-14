# Closing and corrections

## Lock reviewed dates

A **closed period** is a date range that blocks new entries. Review the [trial balance](./reports#read-the-trial-balance) and record adjustments before closing.

In EZstorages, closing 1–31 January includes both dates. The engine checks the entry’s accounting date, not the day you submit it. An [identical retry](./api#retry-the-same-event) still succeeds because it creates no new entry.

```python
ledger.close_period(date(2026, 1, 1), date(2026, 1, 31))
```

## Reverse without erasing

Suppose the [3 January settlement](./postings#split-a-credit) was recorded by mistake. No refund occurred and no fee was earned. January is already closed.

A **reversal** exchanges the original debits and credits. Posting it on 1 February preserves the January record and corrects the balances in February.

| Account | 3 January | 1 February |
| --- | ---: | ---: |
| Deposits | Debit EUR 75 | Credit EUR 75 |
| Bank | Credit EUR 60 | Debit EUR 60 |
| Fees | Credit EUR 15 | Debit EUR 15 |

```python
ledger.reverse(settlement.id, date=date(2026, 2, 1), description="Cancel incorrect settlement")
print(bank.balance())               # 6500
print(ledger["deposits"].balance())  # -7500
print(ledger["fees"].balance())      # 0
```

Bank rises from [EUR 5](./reports) to EUR 65. The business again owes EUR 75 and shows no fee income. If a different transaction occurred, record it separately in an open period.
