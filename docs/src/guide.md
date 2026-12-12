# Accounting basics

A ledger holds accounts and journals for one accounting scope, such as a company.
An account groups movements, such as bank receipts or sales. A journal records
one business event across at least two accounts.

## Debits and credits

A debit is not inherently an increase or an expense. Its effect depends on the
account:

| Account category | Increase | Decrease |
| --- | --- | --- |
| Assets, such as bank and receivables | Debit | Credit |
| Expenses, such as rent | Debit | Credit |
| Liabilities, such as payables | Credit | Debit |
| Equity, such as contributed capital | Credit | Debit |
| Income, such as sales | Credit | Debit |

The accounting equation is:

$$
\text{Assets} = \text{Liabilities} + \text{Equity}
$$

ezstorage represents debits as positive amounts and credits as negative amounts.
Every journal must satisfy:

$$
\sum_{i=1}^{n} a_i = 0
\qquad\Longleftrightarrow\qquad
\text{Total debits} = \text{Total credits}
$$

## Example: the owner deposits CHF 1,000

The company receives an asset and owes the corresponding value to its owner as
equity. Bank increases by a debit; capital increases by a credit.

<svg viewBox="0 0 640 150" role="img" aria-labelledby="capital-flow-title" style="display:block;width:100%;max-width:640px;margin:24px 0;color:var(--vp-c-text-1)">
  <title id="capital-flow-title">Initial capital journal: bank debit of 1,000 CHF balances capital credit of 1,000 CHF.</title>
  <g fill="none" stroke="currentColor" stroke-width="1.5">
    <rect x="8" y="20" width="240" height="110" rx="8"/>
    <rect x="392" y="20" width="240" height="110" rx="8"/>
    <path d="M260 75h120m-10-8 10 8-10 8"/>
  </g>
  <g fill="currentColor" text-anchor="middle" font-size="17">
    <text x="128" y="55">1000 Bank</text>
    <text x="128" y="85">Debit +1,000.00</text>
    <text x="512" y="55">3000 Capital</text>
    <text x="512" y="85">Credit −1,000.00</text>
    <text x="320" y="112" font-size="14">One journal</text>
  </g>
</svg>

```python
await accounting.transfer(
    date=date(2026, 1, 1), key="capital:1", description="Initial capital", debit=bank, credit=capital, amount="1000.00"
)
```

Here `date` comes from `datetime`; `accounting`, `bank`, and `capital` are created
in [getting started](./getting-started.md).

The signed amounts add to zero, but the company now holds CHF 1,000 in its bank
account. A balanced journal preserves the accounting equation; it does not mean
every account has a zero balance.

## Example: pay CHF 120 rent

| Account | Debit | Credit | Signed amount |
| --- | ---: | ---: | ---: |
| Rent expense | 120.00 | — | +120.00 |
| Bank | — | 120.00 | −120.00 |

After both journals, bank has a debit-positive balance of CHF 880.00. Capital
remains credit-positive in financial presentation, but its stored net is
`-1000.00`. Rent has a debit-positive balance of `120.00`.

$$
880.00 + 120.00 - 1000.00 = 0
$$

## Choose the right report

The [journal](./reports.md#journal) answers “what happened?” The
[trial balance](./reports.md#trial-balance) answers “what moved on each account?”
Use [financial statements](./statements.md) to group accounts into a balance
sheet and income statement.

An all-history trial balance includes opening entries and every posted movement.
A date-range trial balance shows only movements in that range; it is not
automatically a closing balance.
