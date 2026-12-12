<script setup lang="ts">
const { account, tax } = defineProps<{ account: string; tax: number }>()
</script>

<template>
  <svg class="lesson" viewBox="0 0 420 164" role="img"
    :aria-label="`${account} debit ${(100 + tax).toFixed(2)} balances revenue credit 100 and VAT credit ${tax.toFixed(2)}`">
    <path d="M154 82H178C213 82 195 42 230 42H255M178 82C213 82 195 122 230 122H255" class="trace"/>
    <circle cx="178" cy="82" r="4" fill="var(--inflow)"/>
    <rect x="12" y="49" width="142" height="66" rx="10" class="debit-box"/>
    <rect x="255" y="11" width="153" height="62" rx="10" class="credit-box"/>
    <rect x="255" y="91" width="153" height="62" rx="10" class="credit-box"/>
    <g text-anchor="middle">
      <text x="83" y="75">{{ account }}</text>
      <text x="83" y="100" class="plus">+{{ (100 + tax).toFixed(2) }}</text>
      <text x="331" y="35">Revenue</text>
      <text x="331" y="58" class="minus">−100.00</text>
      <text x="331" y="115">VAT payable</text>
      <text x="331" y="138" class="minus">−{{ tax.toFixed(2) }}</text>
    </g>
  </svg>
</template>
