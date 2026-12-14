# Balances and periods

Continue with `ledger` and `cash` from [Journal entries](./postings). At the end of January 2026, the shop counts €80 in the drawer. How can you check that amount against the ledger?

## Review the cash history

The €80 repair and €50 deposit brought in €130. Returning the €50 deposit leaves €80 in the drawer.

Use `cash.journal()` to trace each change, including the incorrect refund and its reversal. Amounts below are in cents.

```python
for entry in cash.journal():
    for line in entry.postings:
        if line.account == "cash":
            print(entry.date, entry.description, line.amount)
```

| Date | Description | Change (cents) |
| --- | --- | ---: |
| 2 Jan | | +8,000 |
| 5 Jan | Refundable tool deposit | +5,000 |
| 6 Jan | Refund less tool hire fee | −3,000 |
| 7 Jan | Cancel incorrect refund | +3,000 |
| 7 Jan | Full deposit refund | −5,000 |

`cash.journal()` returns complete entries involving Cash. The `if` condition selects just the cash lines for display. Use `ledger.journal()` to include entries for all accounts.

## Compare dates

A **period** is a range of dates. The **opening balance** is the amount just before the period starts. The **movement** is the net change during the period. Add the two to find the **closing balance**.

For 6–7 January, the shop starts with €130. The incorrect refund and its reversal cancel. The full refund reduces cash by €50, leaving €80.

```python
start = "2026-01-06"
end = "2026-01-07"
print(cash.balance(end="2026-01-05"))  # 130.00
print(cash.balance(start=start, end=end))  # -50.00
print(cash.balance(end=end))  # 80.00
```

`balance()` returns a Python `Decimal` in major units (euros here) with two decimal places. Journal postings and trial balance totals use integer minor units (cents here).

`balance()`, `journal()` and `trial_balance()` include both boundary dates. Omit `start` to include all earlier entries. Omit `end` to include all later entries, even those dated in the future.

## Read the trial balance

A **trial balance** groups debits and credits by account. Use it to check whether the deposit and the incorrect fee still have outstanding balances.

For example, Hire has a €20 credit for the fee and a €20 debit for its reversal. Its **net balance**, debits minus credits, is zero.

```python
month_end = "2026-01-31"
for row in ledger.trial_balance(end=month_end):
    print(row.account, row.debit, row.credit, row.net)
```

| Account | Debits (cents) | Credits (cents) | Net (cents) |
| --- | ---: | ---: | ---: |
| `cash` | 16,000 | 8,000 | 8,000 |
| `deposits` | 10,000 | 10,000 | 0 |
| `hire` | 2,000 | 2,000 | 0 |
| `repairs` | 0 | 8,000 | −8,000 |

The cash balance matches the drawer. Deposits and Hire still appear because both had activity in January. Only accounts with postings in the selected dates appear.

## Close a period

After checking January's entries against the receipts, block new entries dated 1–31 January. A **closed period** includes both dates.

```python
ledger.close_period("2026-01-01", month_end)
for period in ledger.closed_periods():
    print(period.start, period.end)  # 2026-01-01 2026-01-31
```

The lock applies to the entry date. If you later discover a mistake, date the reversal in an open period. Repeating the same closure returns the existing period. A different overlapping range raises `ValueError`.

When you finish, release the database connections. This discards the in-memory example.

```python
ledger.close()
```
