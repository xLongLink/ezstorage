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
- 💱 **Amounts**: For €75, pass `75`, `75.0`, or `Decimal("75.00")`. The ledger rounds each line to cents, with ties rounded away from zero.
- 🔁 **Retries and corrections**: Retry a request without duplicating it. Reverse mistakes while keeping the original entry.
- 🔒 **Period locks**: Close a date range to prevent new postings after review.
- 📊 **Balances**: Use `cash.balance()` for one account or `ledger.balance()` for the trial balance. Both accept `start` and `end` dates.

<br />

## Getting started

Requires Python 3.12 or later.

```bash
pip install ezstorages
```

```python
from ezstorages import Ledger

ledger = Ledger()
cash = ledger["cash"]
repairs = ledger["repairs"]
ledger += repairs >> cash(80.00)
entry = ledger.record(cash >> ledger["electricity"](30.00), description="Electricity bill")
print(cash.balance())  # 50.00
ledger.close()
```

`>>` credits the left side and debits the right. The €80 receipt less the €30 bill leaves €50 in cash. Use `+=` for a standalone entry or `record()` to supply a description and get the entry back.

`Ledger()` stores entries in memory. Use `Ledger("sqlite:///books.db")` to keep them between runs. To use your own session, import `Ledger` from `ezstorages.sync` or `ezstorages.asyncio`.

**Upgrading from 0.2.1:** `post()` and account expressions now interpret integers as major units. Replace integer cents such as `7500` with `75` before replaying requests or sending new ones. Stored entries and `posting.amount` still use integer cents. No database conversion is needed.

Run the [first example](https://xlonglink.github.io/ezstorage/books.html#ledger) or
[integrate EZstorages into your application](https://xlonglink.github.io/ezstorage/integration.html).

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
