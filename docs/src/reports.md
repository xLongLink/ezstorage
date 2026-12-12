# General ledger

The journal lists transactions by date. The general ledger groups them by account and shows each running balance.

## Date ranges

In the [example ledger](#open-a-temporary-ledger), the owner deposited CHF 1,000 in December. January’s only payment was CHF 120 rent. January activity is −120, but the bank still holds CHF 880.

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
from ezstorages import schemas

filters = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))
closing = schemas.ReportFilter(end=filters.end)

print(await accounting.balance(bank, filters))  # -120.00
print(await accounting.balance(bank, closing))  # 880.00
```

Both dates count. Omit `start` to include earlier entries.

## Journal

Read the journal to see which came first: the owner’s deposit or the rent payment.

<Flow :steps="[['Dec 31', 'Deposit', 'wallet'], ['Jan 10', 'Rent', 'building']]" />

```python
entries = await accounting.journal()
for entry in entries:
    print(entry.date, entry.description)
```

## Running balance

Follow Bank through January. Include December’s deposit so the report can calculate the opening balance.

<Flow :steps="[['Opening', '1,000', 'bank'], ['Jan 10 · Rent', '120', 'building'], ['Closing', '880', 'bank']]" operators="−=" />

```python
from ezstorages import reports

accounts = await accounting.chart()
ledgers = reports.general_ledger(entries, accounts, filters)
cash = next(row for row in ledgers if row.account.id == bank.id)
print(cash.opening)  # 1000.00
for line in cash.lines:
    print(line.date, line.amount, line.balance)  # 2026-01-10 -120.00 880.00
```

## Print the journal

When reviewing rent, show account names instead of IDs. Install the optional tables with `pip install 'ezstorages[console]'`.

<Flow :steps="[['Account ID', '8b7a…', 'book'], ['Printed label', 'Bank', 'bank']]" />

```python
from ezstorages import console

labels = {account.id: account.name or account.code for account in accounts}
console.journal(entries, account_labels=labels)
```

<!--@include: ../examples/start.md-->

<!--@include: ../examples/opening.md-->

<!--@include: ../examples/rent.md-->

<!--@include: ../examples/end.md-->
