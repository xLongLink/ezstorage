<script setup lang="ts">
import { computed } from 'vue';
import { useData } from 'vitepress';
import { sections } from '../sections';

const { page } = useData();
const section = computed(() => {
    for (const { text, items } of sections) {
        const item = items.find(({ link }) => `${link}.md` === `/${page.value.relativePath}`);
        if (item) return { text, icon: item.icon };
    }
});
</script>

<template>
    <SectionIntro :label="section?.text">
        <template v-if="section" #icon>
            <component :is="section.icon" :size="18" aria-hidden="true" />
        </template>
        <slot />
    </SectionIntro>
</template>
