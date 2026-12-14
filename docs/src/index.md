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
.overview .core-links { padding-top: clamp(24px, 7vw, 96px) }
</style>
