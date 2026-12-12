<script setup>
import BalanceLab from '../.vitepress/theme/BalanceLab.vue'
</script>

# Accounting basics

An owner deposits **CHF 1,000**. The business pays **CHF 120** in rent.
Move the slider. What changes? What stays balanced?

<BalanceLab />

## Debits and credits

Each journal entry has two sides. **Debits (+) and credits (−) must cancel.**

<svg class="lesson" viewBox="0 0 420 168" role="img" aria-label="Debits increase assets and expenses. Credits increase liabilities, equity and income.">
  <rect class="debit-box" x="12" y="12" width="192" height="144" rx="10"/>
  <rect class="credit-box" x="216" y="12" width="192" height="144" rx="10"/>
  <g text-anchor="middle">
    <text class="plus" x="108" y="43">Debit +</text>
    <text class="minus" x="312" y="43">Credit −</text>
    <path d="M28 57H188M232 57H392" class="trace"/>
    <text x="108" y="89">↑ Assets</text>
    <text x="108" y="119">↑ Expenses</text>
    <text x="312" y="83">↑ Liabilities</text>
    <text x="312" y="110">↑ Equity</text>
    <text x="312" y="137">↑ Income</text>
  </g>
</svg>

To decrease an account, use the opposite side.

## Example: the owner deposits CHF 1,000

| Debit (+) | Credit (−) |
| --- | --- |
| Bank +1,000 | Capital −1,000 |

Both the bank balance and the owner's equity increase. [Run the deposit in Python](./getting-started#post-your-first-journal).

## Example: pay CHF 120 rent

| Debit (+) | Credit (−) |
| --- | --- |
| Rent expense +120 | Bank −120 |

**CHF 880 remains in the bank.** Rent reduces earnings, not contributed capital.

::: details Check the accounting equation
$$
\text{Assets} = \text{Liabilities} + \text{Equity}
$$

$$
880 = 0 + (1{,}000 - 120)
$$

The signed account balances also sum to zero:

$$
\sum_i a_i = 880 + 120 - 1{,}000 = 0
$$
:::

## Choose the right report

- [Journal](./reports#journal) — each event.
- [Trial balance](./reports#trial-balance) — totals by account.
- [Financial statements](./statements) — profit, assets and cash flow.
