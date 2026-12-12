<script setup lang="ts">
import { computed, ref } from 'vue'
import { CodeXml, Landmark, Wallet, House, TrendingUp } from '@lucide/vue'

const bank = { name: 'Bank', variable: 'bank', icon: Landmark }
const examples = [
  {
    name: 'Deposit capital', amount: '1000.00', debit: bank,
    credit: { name: 'Capital', variable: 'capital', icon: Wallet },
    effect: 'Bank ↑ · Owner’s equity ↑ · Income unchanged'
  },
  {
    name: 'Pay rent', amount: '120.00', credit: bank,
    debit: { name: 'Rent expense', variable: 'rent', icon: House },
    effect: 'Rent expense ↑ · Bank ↓ · Profit ↓'
  },
  {
    name: 'Cash sale', amount: '300.00', debit: bank,
    credit: { name: 'Sales income', variable: 'sales', icon: TrendingUp },
    effect: 'Bank ↑ · Sales income ↑ · Profit ↑'
  }
]
const current = ref(examples[0])
const amount = computed(() => Number(current.value.amount).toLocaleString('en-US', { minimumFractionDigits: 2 }))
const showCode = ref(false)
</script>

<template>
  <div class="example">
    <div class="toolbar">
      <button v-for="item in examples" :key="item.name" :aria-pressed="current.name === item.name"
        @click="current = item">{{ item.name }}</button>
      <button class="python" :aria-expanded="showCode" @click="showCode = !showCode">
        <CodeXml :size="17" /> Python
      </button>
    </div>
    <div aria-live="polite">
      <div class="diagram">
        <div class="side">
          <span><component :is="current.debit.icon" />{{ current.debit.name }}</span>
          <b>+{{ amount }}</b>
          Debit · CHF
        </div>
        <div class="balance">
          <svg viewBox="0 0 144 82" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M72 8V74M50 74H94M24 17H120"/>
            <path d="M6 51L24 17 42 51M102 51L120 17 138 51" stroke-width="1.5"/>
            <circle cx="72" cy="17" r="6" fill="var(--vp-c-bg)"/>
            <path d="M4 51H44C40 71 8 71 4 51Z" fill="var(--inflow)" stroke="none"/>
            <path d="M100 51H140C136 71 104 71 100 51Z" fill="var(--credit)" stroke="none"/>
          </svg>
          Net CHF 0.00
        </div>
        <div class="side credit">
          <span><component :is="current.credit.icon" />{{ current.credit.name }}</span>
          <b>−{{ amount }}</b>
          Credit · CHF
        </div>
      </div>
      <div class="effect">{{ current.effect }}</div>
      <div v-if="showCode" class="snippet">
        With <strong>{{ current.debit.name }}</strong> and <strong>{{ current.credit.name }}</strong> already <a href="./ledger.html#chart-of-accounts">created</a>:
        <pre><code>await accounting.transfer(
    debit={{ current.debit.variable }},
    credit={{ current.credit.variable }},
    amount="{{ current.amount }}",
    date=date(2026, 1, 1),
    key="{{ current.credit.variable }}:{{ current.debit.variable }}:1",
    description="{{ current.name }}",
)</code></pre>
      </div>
    </div>
  </div>
</template>

<style scoped>
.example { border: 1px solid var(--vp-c-divider); border-radius: 14px; overflow: hidden; font-size: 14px }
.toolbar, button, .side span, .balance { display: flex; align-items: center; gap: 8px }
.toolbar { padding: 12px 16px; border-bottom: 1px solid var(--vp-c-divider); flex-wrap: wrap }
button { padding: 6px 12px; border-radius: 7px; color: var(--vp-c-text-2); font-weight: 550 }
button:hover { background: var(--vp-c-bg-soft) }
button[aria-pressed=true], button[aria-expanded=true] { background: var(--vp-c-brand-soft); color: var(--vp-c-brand-1) }
.python { margin-left: auto }
.diagram {
  display: grid; grid-template-columns: 1fr 28% 1fr; align-items: center; text-align: center;
  padding: 32px 9% 20px;
  background: radial-gradient(var(--vp-c-divider) .8px, transparent 1px) center / 16px 16px;
}
.side {
  color: var(--vp-c-brand-1); background: var(--vp-c-bg); border: 1px solid color-mix(in srgb,currentColor 40%,transparent);
  box-shadow: 0 3px 0 color-mix(in srgb,currentColor 12%,transparent); border-radius: 12px;
  font-weight: 500; font-size: 13px; padding: 16px 4px;
}
.credit { color: #485fc0 }
:global(.dark .example .credit) { color: #acbfff }
.side span { justify-content: center; font-size: 16px; color: var(--vp-c-text-1); font-weight: 600 }
.side svg { width: 19px }
.side b { display: block; font-size: clamp(17px, 2vw, 26px); letter-spacing: -.03em; margin: 8px 0 3px }
.balance { flex-direction: column; gap: 4px; color: var(--vp-c-text-2); font-size: 12px; position: relative }
.balance svg { width: 75%; max-width: 130px }
.effect { padding: 10px 20px 22px; text-align: center; color: var(--vp-c-text-2); line-height: 1.6 }
.snippet { padding: 20px; border-top: 1px solid var(--vp-c-divider) }
.snippet pre { margin-top: 12px; padding: 16px; background: var(--vp-c-bg-alt); border-radius: 8px; overflow: auto }
@media (max-width: 700px) {
  .toolbar { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; padding: 8px }
  button { justify-content: center; font-size: 12px; padding: 7px 0 }
  .python { margin: 0 }
  .diagram { padding: 20px 10px 4px; grid-template-columns: 1fr 1fr; gap: 12px }
  .side span { font-size: 13px; flex-direction: column }
  .balance { grid-column: 1 / -1; grid-row: 2; flex-direction: row; justify-content: center }
  .balance svg { width: 60px }
}
</style>
