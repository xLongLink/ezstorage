<script setup lang="ts">
defineProps<{ terms: [label: string, amount: string][]; operators: string }>();
</script>

<template>
    <div class="equation">
        <template v-for="([label, amount], index) in terms" :key="index">
            <span v-if="index">{{ operators[index - 1] }}</span>
            <div class="term">
                <span>{{ label }}</span>
                <strong>{{ amount }}</strong>
            </div>
        </template>
    </div>
</template>

<style scoped>
.equation {
    display: flex;
    align-items: center;
    gap: clamp(4px, 1vw, 12px);
    max-width: 560px;
    margin: 20px auto;
    text-align: center;
    font-size: 18px;
    font-variant-numeric: tabular-nums;
}
.term {
    flex: 1;
    min-width: 0;
    padding: 10px 2px;
    background: var(--vp-c-bg-alt);
    border-radius: 8px;
}
.term span {
    display: flex;
    align-items: end;
    justify-content: center;
    font-size: 14px;
    line-height: 1.3;
    color: var(--vp-c-text-2);
    text-wrap: balance;
}
.term strong { display: block; margin-top: 4px }
.term:last-child { background: var(--vp-c-brand-soft) }
.term:last-child strong { color: var(--vp-c-brand-1) }
@media (max-width: 520px) {
    .equation { font-size: 16px }
    .term span { min-height: 2.6em; font-size: 13px; align-items: center }
}
</style>
