# Balances and periods

## Periods

A **period** is a range of dates. `start` and `end` include both dates.

From 6 to 7 January, the duplicate payment and its reversal cancel each other out.

- **Opening balance:** The shop starts with €80.
- **Movement:** The net change is €0.
- **Closing balance:** The shop ends with €80.

```python
start = "2026-01-06"
end = "2026-01-07"
print(cash.balance(end="2026-01-05"))  # 80.00
print(cash.balance(start=start, end=end))  # 0.00
print(cash.balance(end=end))  # 80.00
```

## Trial balance

A **trial balance** lists each account’s total debits, total credits and net balance. Total debits must equal total credits.

On 2 January, the [repair payment](./books#historical-transaction) adds an €80 debit to Cash and an €80 credit to Repairs.

```python
for row in ledger.balance(start="2026-01-02", end="2026-01-02"):
    print(row.account, row.debit, row.credit, row.net)
# cash 80.00 0.00 80.00
# repairs 0.00 80.00 -80.00
```

Use `ledger.balance()` for all dates or `cash.balance()` for Cash alone.

## Closed periods

A **closed period** prevents new entries dated within that period. Close January after checking the entries against the receipts.

```python
ledger.close_period("2026-01-01", "2026-01-31")
for period in ledger.closed_periods():
    print(period.start, period.end)  # 2026-01-01 2026-01-31
```

If you find a mistake after closing January, record the reversal in an open period.
