<script setup>
import BalanceLab from '../.vitepress/theme/BalanceLab.vue'
</script>

# Accounting basics

Start with **CHF 1,000**. How much is left after rent?

<BalanceLab />

## Debits and credits

In double-entry accounting, the two sides of each transaction add up to zero.

| Transaction | Debit (+) | Credit (−) |
| --- | --- | --- |
| Owner deposit | Bank +1,000 | Capital −1,000 |
| Pay rent | Rent +120 | Bank −120 |

::: details Why is capital negative?
Capital is the owner’s contribution. A minus sign marks a credit.
It increases capital but decreases the bank balance.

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
:::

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
