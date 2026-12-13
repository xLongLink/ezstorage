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

Double-entry bookkeeping, exact monetary calculations, and financial reporting for your application.

<template #install>

```sh
pip install ezstorages
```

</template>
</Landing>
