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
- Settings: Bank and cash accounts

Banking records money in and money out, with totals and net movement. Sales registers customer invoices and records full or partial payments as linked money-in transactions. Registering an unpaid invoice does not change cash totals.

Add named bank or cash accounts in **Settings**, with the balance before any movements recorded here. Opening balances may be negative for overdrafts and are not counted as income or spending. Every new transaction and invoice payment requires an account. Current account balances include openings, non-voided external transactions, and non-voided internal transfers. Transfers can overdraw an account; balances record actual movements rather than authorizing bank payments.

Use **Transfer money** to move funds between different company accounts. A transfer is one record with two balance effects, excluded from company-wide money-in/out totals and invoice matching. **Void transfer** removes both effects together and retains the reason and audit history. A real return transfer should be recorded as a new transfer, not a void.

Fresh installations start with no accounts. Existing bookkeeping data is unchanged by migration-history consolidation. External API clients must supply `account_id` when creating a transaction or recording an invoice payment.

Invoices show paid and outstanding amounts, settlement status, and payment history. Deposits and instalments can be received into different accounts. A £1,000 invoice receiving £300 shows £700 outstanding and adds only £300 to cash. Overpayments are rejected. An outstanding invoice is overdue after its due date, using UTC; partially paid invoices can also be overdue. The settlement date is the latest non-voided payment date and is shown only when the invoice is fully paid.

If a receipt is already recorded in Banking, use **Match existing receipt** on its open invoice instead of recording a new payment. Matching links an unmatched, non-voided incoming transaction no larger than the outstanding amount, dated on or after the invoice's issue date, without changing cash totals. Each receipt can be matched only once; an invoice can have multiple receipts. Splitting one receipt between invoices is not supported.

Payment API requests require `amount`, `paid_on`, and `account_id` form fields, plus a client-generated UUID in the `request_id` query parameter. Reuse that ID with identical fields when retrying the same payment attempt; use a new ID for each separate instalment, even if its amount, account, and date are identical. Reusing an ID with different fields or after its payment was voided returns a conflict. Existing full-payment records remain valid.

Use **Void** in Money in / out to correct an incorrect transaction, with a required reason. The original amount, date, description, invoice link, creation attribution, and void attribution remain available in the cashbook/API history. Voiding a linked payment increases its invoice's outstanding amount by exactly that payment, leaving other payments in place. Voiding is final; enter a corrected transaction separately. Record genuine refunds as new cash movements rather than voiding the original payment.

**Contacts** provides a searchable customer/supplier table with optional email, tax ID, and billing address. Add or edit details, and archive contacts instead of deleting them. Archived contacts remain searchable and can be restored from their row menu. Invoice customer names are still entered independently; contact-to-invoice linking is not implemented yet.

Use one bookkeeping currency for all amounts, with up to two decimal places. Tax calculations, invoice generation, and double-entry accounting are not implemented. Purchases, Accounting, Taxes, Reports, and Documents remain placeholders.

<br />

## Migrate changes

The migration history is consolidated into one initial migration at revision `2921f2a4392d`. Databases already at that revision require no schema or data changes. Databases on an older revision must first upgrade using the previous migration chain; do not simply stamp an older schema as current.

After changing database models, generate and apply a new migration:

```bash
uv run longlink migrate
```

To apply committed migrations to an existing installation without generating new revisions, back up the database and run:

```bash
uv run python -m longlink.database.migrations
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
