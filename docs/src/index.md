---
title: Overview
pageClass: overview
sidebar: false
editLink: false
lastUpdated: false
next: false
---

<script setup>
import { ArrowLeftRight, BookOpen, CalendarCheck, FileChartColumn, Wallet } from '@lucide/vue'
</script>

<header class="intro">

<img src="/mark.svg" alt="" width="56" height="56" />

# Double-entry accounting for Python

EZstorages records balanced entries and calculates reports. Your application chooses the accounts and workflows.

</header>

<div class="install-command">

```sh
pip install ezstorages
```

</div>

<nav class="core-links" aria-label="Core principles">
  <a href="./books.html">
    <span class="core-link-content">
      <strong><BookOpen :size="20" :stroke-width="1.5" aria-hidden="true" /> Books and accounts</strong>
      <span>Define one set of books and choose its accounts.</span>
    </span>
  </a>
  <a href="./amounts.html">
    <span class="core-link-content">
      <strong><Wallet :size="20" :stroke-width="1.5" aria-hidden="true" /> Exact amounts</strong>
      <span>Use decimal inputs and preserve exact minor units.</span>
    </span>
  </a>
  <a href="./postings.html">
    <span class="core-link-content">
      <strong><ArrowLeftRight :size="20" :stroke-width="1.5" aria-hidden="true" /> Balanced postings</strong>
      <span>Record transfers and compound journal entries.</span>
    </span>
  </a>
  <a href="./reports.html">
    <span class="core-link-content">
      <strong><FileChartColumn :size="20" :stroke-width="1.5" aria-hidden="true" /> Balances and reports</strong>
      <span>Read movements, closing balances and statements.</span>
    </span>
  </a>
  <a href="./history.html">
    <span class="core-link-content">
      <strong><CalendarCheck :size="20" :stroke-width="1.5" aria-hidden="true" /> Retries and corrections</strong>
      <span>Retry safely, lock periods and reverse mistakes without erasing history.</span>
    </span>
  </a>
</nav>
