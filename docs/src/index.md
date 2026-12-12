---
title: Overview
pageClass: overview
aside: false
next: false
---

<script setup>
import { withBase } from 'vitepress'
import { chapters } from '../.vitepress/chapters'
</script>

<div class="intro">

# EZstorages

Record payments and track balances in Python.

```sh
pip install ezstorages
```

<img src="/books.svg" alt="" width="440" height="276" />
</div>

<nav class="topics" aria-label="Chapters">
  <a v-for="chapter in chapters" :key="chapter.link" :href="withBase(chapter.link + '.html')">
    {{ chapter.text }}
  </a>
</nav>
