---
title: Overview
pageClass: overview
sidebar: false
layout: page
---

<script setup>
import LedgerBackground from '../.vitepress/theme/LedgerBackground.vue'
import { features } from '../.vitepress/sections'
</script>

<Landing :features="features">
  <template #background><LedgerBackground /></template>
  <template #title>Accounting <span>Engine</span></template>

Record business events and balanced journal entries in the same Python database transaction.

<template #install>

```sh
pip install ezstorages
```

</template>
</Landing>

<style>
.overview .intro {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 280px), 1fr));
    column-gap: 20px;
    @media (max-width: 640px) { column-gap: 14px }
    & > :not(.install-command) { grid-column: 1 / -1 }
    & .install-command { width: 100%; container-type: inline-size }
    @container (max-width: 300px) {
        & .install-command .language-sh code { font-size: 13px }
    }
}
.overview .core-links { padding-top: clamp(24px, 7vw, 96px) }
</style>
