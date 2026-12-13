<script setup lang="ts">
import { ref } from 'vue';

const showConsole = ref(false);
</script>

<template>
    <div class="code-example">
        <div class="blocks">
            <div class="toolbar">
                <button
                    type="button"
                    role="switch"
                    aria-label="Show console output"
                    :aria-checked="showConsole"
                    :title="showConsole ? 'Show Python code' : 'Show console output'"
                    @click="showConsole = !showConsole"
                ></button>
            </div>
            <div class="panels">
                <div :inert="showConsole"><slot /></div>
                <div :inert="!showConsole"><slot name="console" /></div>
            </div>
        </div>
    </div>
</template>

<style scoped>
.panels {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    background: var(--vp-code-block-bg);
}
.panels > div { grid-area: 1 / 1 }
.panels > [inert] { visibility: hidden }
.toolbar {
    display: flex;
    justify-content: flex-end;
    padding-inline: 12px;
    background: var(--vp-code-block-bg);
    border-bottom: 1px solid var(--vp-c-divider);
}
button {
    display: grid;
    align-items: center;
    width: 34px;
    height: 34px;
    border-radius: 6px;
}
button::before, button::after {
    content: '';
    grid-area: 1 / 1;
    border-radius: 20px;
}
button::before {
    height: 20px;
    background: #737378;
}
button::after {
    width: 14px;
    height: 14px;
    margin-left: 3px;
    background: white;
}
button[aria-checked="true"]::before { background: #087969 }
button[aria-checked="true"]::after { transform: translateX(14px) }
button:focus-visible { outline: 2px solid var(--vp-c-text-1) }
@media (prefers-reduced-motion: no-preference) {
    button::after { transition: transform .15s }
}
</style>
