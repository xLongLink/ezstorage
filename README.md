<div align="center">

<img src="https://raw.githubusercontent.com/xLongLink/ezstorage/main/docs/src/public/hero-mark.svg" alt="" width="120" />

<h1>EZstorages</h1>

<h3>Double-entry accounting for Python applications</h3>

Record balanced entries in SQLite or PostgreSQL.<br />
Use a synchronous script or your application's existing async session.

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

Synchronous SQLite needs no extra driver. For async SQLite, install `ezstorages[aiosqlite]`. For async PostgreSQL, install `ezstorages[asyncpg]`.

Run the [standalone quickstart](https://xlonglink.github.io/ezstorage/start.html).

<br />

## How it works

Suppose you receive a refundable deposit of EUR 75. Your bank balance increases,
but you owe the money back. Debit Bank and credit a liability account called Deposits.

```text
Account     Debit     Credit    Signed amount (EUR)
Bank        75.00                        +75.00
Deposits               75.00             -75.00
Total       75.00      75.00               0.00
```

EZstorages represents debits as positive amounts and credits as negative amounts.
The entry balances because the signed amounts sum to zero. The deposit increases
both cash and liabilities without increasing income.

See [how the engine works](https://xlonglink.github.io/ezstorage/architecture.html)
for the package structure, database tables and transaction lifecycle.

<br />

## Where it can be used

- 🐍 **Standalone scripts**: Use `ezstorages.Accounting` with a SQLAlchemy `Session` to [reopen a ledger](https://xlonglink.github.io/ezstorage/api.html#reopen-a-ledger) and read balances.
- 🔄 **Async applications**: Use `ezstorages.asyncio.Accounting` with an `AsyncSession` for [SQLite](https://xlonglink.github.io/ezstorage/sqlite.html#asynchronous) or [PostgreSQL](https://xlonglink.github.io/ezstorage/postgresql.html#asynchronous).
- 🧩 **[LongLink](https://github.com/xLongLink/longlink) Solutions**: Map events in your Solution to entries in the database selected for the authorized user.

<br />

## Why EZstorages

Your application decides what a payment means. A refundable deposit creates a
liability, while payment for a completed sale may settle an outstanding invoice.
EZstorages applies the same balance, retry and period rules to both.

Your application controls access, schema migrations and transactions. You can
save a payment and its accounting entry in one transaction, so both succeed
or both roll back.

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
