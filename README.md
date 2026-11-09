<div align="center">

# Blackhole

A simple, general-purpose accounting application for small businesses, built with LongLink.

</div>

<br />

## Getting Started

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) to get started

```bash
uv sync
uv run longlink dev
```

Open http://127.0.0.1:1707 to preview the application.

## Accounting workspace

- Overview: Financial health
- Sales: Invoices and customers
- Purchases: Bills and expenses
- Banking: Transactions and matching
- Contacts: Customers and suppliers
- Accounting: Accounts and journals
- Taxes: VAT and tax summaries
- Reports: Financial statements
- Documents: Receipts and files

These sections are empty starting points. Accounting models, workflows, and reports are not implemented yet.

<br />

## Migrate changes

After changing database models, generate and apply a new migration:

```bash
uv run longlink migrate
```

<br />

## Release

```bash
git fetch origin main
git tag v0.0.0 origin/main
git push origin v0.0.0
```

<br />

---

<div align="center">
LongLink 2026

</div>

---
