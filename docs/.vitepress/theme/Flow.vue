<script setup lang="ts">
import { Banknote, BookOpen, Building2, CalendarDays, CheckCheck, Coins, Database, FileText, Landmark, Lightbulb, LockKeyhole, Receipt, Scale, Wallet } from '@lucide/vue';

const icons = {
    bank: Landmark, bill: Receipt, book: BookOpen, cash: Banknote, date: CalendarDays,
    file: FileText, lock: LockKeyhole, store: Database, wallet: Wallet, building: Building2,
    power: Lightbulb, coins: Coins, balance: Scale, check: CheckCheck
};
type Step = [label: string, value: string, icon: keyof typeof icons];
const { steps, operators = '' } = defineProps<{ steps: Step[]; operators?: string }>();
</script>

<template>
    <svg class="lesson flow" :class="{ pair: steps.length === 2 }" :viewBox="`0 0 ${steps.length * 156} 126`" role="img"
        :aria-label="steps.map(([label, value], i) => `${i ? (operators[i - 1] || 'then') + ' ' : ''}${label}: ${value}`).join(' ')">
        <g v-for="([label, value, icon], i) in steps" :key="label + i" :transform="`translate(${78 + i * 156} 0)`">
            <text v-if="operators[i - 1]" x="-78" y="71" font-size="22">{{ operators[i - 1] }}</text>
            <path v-else-if="i" d="M-90 63h24m-7-7 7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" />
            <rect x="-61" y="10" width="122" height="106" rx="10" :class="i === steps.length - 1 ? 'debit-box' : 'credit-box'" />
            <component :is="icons[icon]" x="-14" y="22" :size="28" :stroke-width="1.6" />
            <text y="73" font-size="13">{{ label }}</text>
            <text y="98" :class="i === steps.length - 1 ? 'plus' : 'minus'">{{ value }}</text>
        </g>
    </svg>
</template>

<style scoped>
.flow { text-anchor: middle; max-width: 520px }
.flow.pair { max-width: 360px }
</style>
