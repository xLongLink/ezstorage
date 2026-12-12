<script setup lang="ts">
import { ref } from 'vue'

const rent = ref(120)
</script>

<template>
  <figure class="lab">
    <label>
      Rent paid
      <input v-model.number="rent" type="range" min="0" max="1000" step="10" :aria-valuetext="`${rent} CHF`">
      <output>CHF {{ rent }}</output>
    </label>
    <svg class="lesson" viewBox="0 0 420 168" role="img" aria-label="Bank plus rent expense always equals the original capital">
      <text x="20" y="24">Bank {{ 1000 - rent }}</text>
      <text x="400" y="24" text-anchor="end">Rent {{ rent }}</text>
      <rect x="20" y="35" :width="380 - rent * .38" height="25" rx="4" fill="var(--inflow)"/>
      <rect :x="400 - rent * .38" y="35" :width="rent * .38" height="25" rx="4" fill="var(--spend)"/>
      <path d="M20 82H170M250 82H400" class="trace"/>
      <text x="210" y="88" text-anchor="middle" font-size="22">=</text>
      <rect x="20" y="104" width="380" height="25" rx="4" fill="var(--credit)"/>
      <text x="20" y="152">Starting capital</text>
      <text x="400" y="152" text-anchor="end">1,000</text>
    </svg>
    <figcaption aria-live="polite">CHF 1,000 − {{ rent }} rent = CHF {{ 1000 - rent }} left in the bank</figcaption>
  </figure>
</template>

<style scoped>
.lab { font-variant-numeric: tabular-nums; margin: 20px 0 }
label { display: flex; align-items: center; gap: 12px; font-size: 14px; font-weight: 600 }
input { flex: 1; min-width: 50px; accent-color: var(--vp-c-brand-1); cursor: pointer }
output { min-width: 80px; text-align: right }
figcaption { text-align: center; font-size: 14px }
</style>
