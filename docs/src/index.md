---
title: Overview
pageClass: overview
sidebar: false
layout: page
---

<script setup>
import { ArrowLeftRight, BookOpen, CalendarCheck, FileChartColumn, Plug, Wallet } from '@lucide/vue'
</script>

<main class="vp-doc">

<header class="intro">

<div class="intro-copy">

# Python accounting

Double-entry bookkeeping and financial reports for your app.

<div class="install-command">

```sh
pip install ezstorages
```

</div>

</div>

<img src="/hero-mark.svg" alt="" width="320" height="300" />

</header>

<nav class="core-links" aria-label="Features">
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
  <a href="./integration.html">
    <span class="core-link-content">
      <strong><Plug :size="20" :stroke-width="1.5" aria-hidden="true" /> Host integration</strong>
      <span>Save journal entries in your application’s database transaction.</span>
    </span>
  </a>
</nav>

</main>
