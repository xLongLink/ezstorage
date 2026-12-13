---
title: Overview
pageClass: overview
next: false
---

<script setup>
import { withBase } from 'vitepress'
import { sectors } from '../.vitepress/accounts'
</script>

<div class="intro">

# EZstorages

Follow a furniture shop from its first deposit to its financial statements. Each chapter explains the accounting behind the Python examples.

```sh
pip install ezstorages
```

<img src="/books.svg" alt="" width="440" height="276" />
</div>

<nav class="topics" aria-label="Chapters">
  <a v-for="sector in sectors" :key="sector.link" :href="withBase(sector.link + '.html')">
    <component :is="sector.icon" :size="24" :stroke-width="1.75" aria-hidden="true" />
    <strong>{{ sector.text }}</strong>
    <span>{{ sector.subtitle }}</span>
  </a>
</nav>
