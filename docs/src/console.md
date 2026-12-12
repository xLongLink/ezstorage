# Console tables

Install the optional Rich dependency from a checkout:

```sh
pip install '.[console]'
```

The accounting engine does not import Rich. Import the console module only
where you need terminal output.

## Journal and trial balance

```python
from ezstorage import console, schemas

filters = schemas.ReportFilter()
entries = await accounting.journal(filters)
balances = await accounting.trial_balance(filters)

labels = {balance.account.id: balance.account.name or balance.account.code for balance in balances}
console.journal(entries, account_labels=labels)
console.trial_balance(balances)
```

For a CHF 1,000 capital deposit:

```text
                    Trial balance

  Code    Account      Debit     Credit         Net
 ───────────────────────────────────────────────────
  1000    Bank      1,000.00       0.00    1,000.00
  3000    Capital       0.00   1,000.00   -1,000.00

  Total             1,000.00   1,000.00        0.00
```

Both functions print a table and return `None`. They accept any iterable,
including a generator, and preserve its order. They do not query the database.

Journal rows show accounting date, reference key, description, account, debit,
and credit. Dates, references, and descriptions appear once per entry. Positive
base amounts are debits; negative base amounts appear as positive credits.
Cost center and foreign-currency columns appear only when present in the input.
Foreign amounts retain their sign and are not totaled across currencies.

The journal uses UUIDs for accounts without a host-supplied label. Pass an
`account_labels` mapping from account UUID to display text to show your chart of
accounts. The trial balance shows account codes and uses account names where
available, falling back to codes. The same mapping can override its labels.
Labels, descriptions, and titles are literal text, not Rich markup.

The trial balance shows gross debit, gross credit, and debit-positive signed
net amounts. Both tables include totals for the supplied rows, including zero
totals for empty input. A filtered subset is not necessarily balanced. Totals
are exact and independent of the ambient Decimal precision.

Base amounts use two decimal places and comma thousands separators, without
assuming a currency symbol. Use report results from the accounting engine;
base values with fractional minor units are rejected rather than rounded.

## Financial statements

Pass a [financial statement](./statements) directly to `console.statement`.
It displays the calculated totals and flags unclassified accounts or cash flows.

```python
from ezstorage import reports

console.statement(reports.balance_sheet(balances))
console.statement(reports.income_statement(balances))
console.statement(reports.cash_flow_statement(entries, await accounting.chart(), filters))
```

## Output destination

Pass a Rich `Console` to control width, color, or the destination:

```python
from rich.console import Console

with open("trial-balance.txt", "w", encoding="utf-8") as report:
    output = Console(file=report, width=120, color_system=None)
    console.trial_balance(balances, console=output, title="January trial balance")
```

Without `console=`, output goes to standard output. Rich adapts to terminal
width and disables ANSI color on redirected output. ASCII streams are
supported. Wider terminals or a larger `Console(width=...)` keep long account
labels and optional journal columns readable.
