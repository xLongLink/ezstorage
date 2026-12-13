<script setup lang="ts">
import { withBase } from 'vitepress';

defineProps<{ src: string; alt: string }>();
</script>

<template>
    <figure class="concept">
        <img :src="withBase(src)" :alt="alt" width="1536" height="768" />
        <figcaption><slot /></figcaption>
    </figure>
</template>

<style scoped>
.concept { display: flex; flex-direction: column; gap: 10px; margin: 28px 0 }
.concept img { width: 100%; height: auto; margin: 0; border-radius: 12px }
figcaption { text-align: center; font-size: 14px; line-height: 1.5; color: var(--vp-c-text-2) }
</style>
