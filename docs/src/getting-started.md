<script setup>
import { Download } from '@lucide/vue'
import { withBase } from 'vitepress'
</script>

# Quickstart

Record a CHF 1,000 deposit in a temporary SQLite database.

<svg class="lesson" viewBox="0 0 420 156" role="img" aria-label="One journal entry in a CHF ledger: debit Bank 1000, credit Capital 1000.">
  <g text-anchor="middle">
    <text x="210" y="28">Owner deposit · CHF</text>
    <path class="trace" d="M210 38V52H106V72M210 52H314V72"/>
    <rect x="14" y="72" width="184" height="70" rx="9" class="debit-box"/>
    <rect x="222" y="72" width="184" height="70" rx="9" class="credit-box"/>
    <text x="106" y="99">1000 · Bank</text>
    <text x="314" y="99">3000 · Capital</text>
    <text x="106" y="125" class="plus">+1,000.00</text>
    <text x="314" y="125" class="minus">−1,000.00</text>
  </g>
</svg>

<div class="actions download">
  <a class="start" :href="withBase('/deposit.py')" download="deposit.py"><Download :size="17" /> Download deposit.py</a>
</div>

In the download folder, run with Python 3.12+:

```sh
python -m pip install "EZstorages>=0.1.0"
python deposit.py
```

```text
Bank balance: 1000.00 CHF
```

## Post your first journal

This call records both sides. Reuse the same `key` when retrying the deposit.

<<< @/public/deposit.py#transfer

::: details View the complete Python script

<<< @/public/deposit.py
:::

::: details Already in the EZstorages repository?

```sh
uv run python docs/src/public/deposit.py
```
:::

**+1,000 − 1,000 = 0.** [Why does the bank still hold CHF 1,000?](./guide)

To keep entries between runs, use a [persistent database](./database) and
[reuse the ledger ID](./ledger#chart-of-accounts).
