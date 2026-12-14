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

Record double-entry journals and check account balances in SQLite or PostgreSQL.

<template #install>

```sh
pip install ezstorages
```

</template>
</Landing>
