<div align="center">

<img src="https://raw.githubusercontent.com/xLongLink/ezstorage/main/docs/src/public/hero-mark.svg" alt="" width="120" />

<h1>EZstorages</h1>

<h3>Double-entry accounting for Python applications</h3>

Record balanced entries in SQLite or PostgreSQL.<br />
Start in memory or use your application's synchronous or asynchronous session.

[![Validation](https://github.com/xLongLink/ezstorage/actions/workflows/validation.yml/badge.svg)](https://github.com/xLongLink/ezstorage/actions/workflows/validation.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://github.com/xLongLink/ezstorage/blob/main/LICENSE)
[![Python versions](https://img.shields.io/pypi/pyversions/ezstorages)](https://pypi.org/project/ezstorages/)
[![PyPI version](https://img.shields.io/pypi/v/ezstorages)](https://pypi.org/project/ezstorages/)

[Documentation](https://xlonglink.github.io/ezstorage/)

</div>

<br />

## What it does

- 📒 **Account codes**: Use codes from your application’s chart of accounts directly in postings.
- ⚖️ **Balanced entries**: Record simple transfers or split an entry across several accounts.
- 💱 **Exact amounts**: Post and report signed integer minor units. For EUR 75, pass `7500` cents.
- 🔁 **Retries and corrections**: Retry a request without duplicating it. Reverse mistakes while keeping the original entry.
- 🔒 **Period locks**: Close a date range to prevent new postings after review.
- 📊 **Balances**: Check balances, inspect journal entries and prepare a trial balance by date.

<br />

## Getting started

Requires Python 3.12 or later.

```bash
pip install ezstorages
```

```python
from ezstorages import Ledger

ledger = Ledger()
```

`Ledger()` stores entries in memory. Use `Ledger("sqlite:///books.db")` to keep them between runs. To use your own session, import `Ledger` from `ezstorages.sync` or `ezstorages.asyncio`.

Run the [standalone quickstart](https://xlonglink.github.io/ezstorage/start.html) or
[integrate EZstorages into your application](https://xlonglink.github.io/ezstorage/integration.html).
For existing ledgers, review the [table migration](https://xlonglink.github.io/ezstorage/databases.html#migrations) before upgrading.

<br />

## Contribute to EZstorages

Install [`uv`](https://docs.astral.sh/uv/) and run these commands from the repository root.
With Docker running, Testcontainers starts PostgreSQL automatically. Without
Docker, pytest skips the PostgreSQL tests.

```bash
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run python -m pytest
uv build
```

<br />

---

<div align="center">

LongLink 2026

[License](https://github.com/xLongLink/ezstorage/blob/main/LICENSE) &nbsp; - &nbsp; [Documentation](https://xlonglink.github.io/ezstorage/) &nbsp; - &nbsp; [Issues](https://github.com/xLongLink/ezstorage/issues)

</div>

---
