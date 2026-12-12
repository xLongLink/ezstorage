# Console tables

Install the optional Rich dependency:

```sh
pip install 'ezstorages[console]>=0.1.1'
```

## Journal and trial balance

```python
from ezstorages import console

balances = await accounting.trial_balance()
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

::: details Print the journal with account names

```python
accounts = await accounting.chart()
labels = {account.id: account.name or account.code for account in accounts}
console.journal(await accounting.journal(), account_labels=labels)
```
:::

::: details Labels, totals and currency formatting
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
:::

## Financial statements

Pass a [financial statement](./statements) directly to `console.statement`.
It displays the calculated totals and flags unclassified accounts or cash flows.

```python
from ezstorages import reports

console.statement(reports.balance_sheet(balances))
console.statement(reports.income_statement(balances))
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
