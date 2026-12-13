<script setup>
import { withBase } from 'vitepress'
import { sectors } from '../.vitepress/accounts'
</script>

# Swiss SME lessons

Follow a furniture shop from its first deposit to its financial statements. The shop uses Swiss francs (CHF) and a Swiss chart of accounts. These are choices for this course. The [Python API](./api) starts with an empty chart.

## Practice script

After [installing EZstorages](./api), save this script as `lesson.py`. The shop is the accounting entity. All accounts in the exercise belong to its ledger.

```python
from ezstorage import Accounting, run


def lesson(accounting: Accounting) -> None:
    accounting.initialize(currency="CHF")
    # Keep the opening deposit from Assets here.
    # Add one exercise below the deposit.


run("sqlite+aiosqlite:///:memory:", lesson, actor="owner", create_tables=True)
```

Paste the [opening deposit from Assets](./assets#post-your-first-journal) at the first comment. Indent the block, including imports, by four spaces. Run `python lesson.py` to see `1000.00`.

Each chapter explores a different scenario after that deposit. Add its blocks in order at the second comment, including expandable examples. Replace just those blocks to try another scenario. Each run replays the script in memory.

## Chart of accounts

Four-digit codes identify accounts. The headings follow the printed groups, which need not match code prefixes. The examples create only the accounts they use.

<nav class="topics" aria-label="Swiss SME chapters">
  <a v-for="sector in sectors" :key="sector.link" :href="withBase(sector.link + '.html')">
    <component :is="sector.icon" :size="24" :stroke-width="1.75" aria-hidden="true" />
    <strong>{{ sector.text }}</strong>
    <span>{{ sector.subtitle }}</span>
  </a>
</nav>

Source: Mattle, Helbling and Pfaff, *Chart of accounts for education and SME* (2023), pp. 2–3. © [veb.ch](https://www.veb.ch/kontenrahmen), Zürich.
