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
- Reports: Categorized cash summaries
- Documents: Receipts and files
- Settings: Bank/cash accounts and categories

Banking records money in and money out, with totals and net movement. Sales registers customer invoices and records full or partial payments as linked money-in transactions. Purchases registers supplier bills and records full or partial payments as linked money-out transactions. Registering an unpaid invoice or bill does not change cash totals.

Transactions, transfers, and invoice/bill payments record completed movements, so their dates must be today or earlier using UTC. Future dates return a validation error; scheduling movements is not supported. Future-dated movements cannot be matched to invoices or bills. Invoice and bill issue/due dates may still be in the future.

Add named bank or cash accounts in **Settings**, with the balance before any movements recorded here. Opening balances may be negative for overdrafts and are not counted as income or spending. Every new transaction and invoice/bill payment requires an account. Current account balances include openings, non-voided external transactions, and non-voided internal transfers. Transfers can overdraw an account; balances record actual movements rather than authorizing bank payments.

Use **Transfer money** to move funds between different company accounts. A transfer is one record with two balance effects, excluded from company-wide money-in/out totals and invoice matching. **Void transfer** removes both effects together and retains the reason and audit history. A real return transfer should be recorded as a new transfer, not a void.

Use **Reconcile account** in Banking to check a bank statement manually. Choose the account, statement date, and closing balance, then select the transactions and transfers that cleared. The first reconciliation starts from the account's opening balance; later reconciliations start from its previous reconciled closing balance. Completion requires an exact zero difference in cents. Statement dates must increase per account and cannot be in the future (UTC). Uncleared movements, including backdated entries, remain available for later statements. An internal transfer can clear on different statements for its source and destination accounts. Reconciliation does not create cash movements or change account balances.

Completed reconciliations retain their original selections and creation attribution. **Undo latest** reopens only an account's latest active statement, requires a reason, and retains the original statement and undo attribution. Reopen later statements first to correct an older statement. Reconciled transactions cannot be voided until their statements are reopened; a transfer requires reopening its reconciled statements on both accounts. Invoice matching remains independent of bank reconciliation. Bank feeds, statement import, automatic matching, and saved reconciliation drafts are not supported.

Reconciliation creation uses a client-generated UUID `request_id` query parameter. Form fields are `account_id`, `date`, `closing` (the signed statement closing balance), and optional repeated `transaction_ids` and `transfer_ids` fields. Identical retries return the saved statement; changed inputs or reuse after undo return a conflict. Use a new UUID for each statement attempt. Empty statements are allowed when the opening and closing balances agree.

Fresh installations start with no accounts, contacts, or categories. External API clients must supply `contact_id` when registering invoices or bills and `account_id` when creating a transaction or recording an invoice/bill payment.

Invoices show paid and outstanding amounts, settlement status, and payment history. Deposits and instalments can be received into different accounts. A £1,000 invoice receiving £300 shows £700 outstanding and adds only £300 to cash. Overpayments are rejected. An outstanding invoice is overdue after its due date, using UTC; partially paid invoices can also be overdue. The settlement date is the latest non-voided payment date and is shown only when the invoice is fully paid.

If a receipt is already recorded in Banking, use **Match existing receipt** on its open invoice instead of recording a new payment. Matching links an unmatched, non-voided incoming transaction no larger than the outstanding amount, dated on or after the invoice's issue date, without changing cash totals. Each receipt can be matched only once; an invoice can have multiple receipts. Splitting one receipt between invoices is not supported.

Supplier bills provide the same outstanding amounts, settlement status, overdue indicator, and payment history for money owed. Choose an active supplier contact, enter its bill reference, dates, and total, then record instalments or match existing outgoing payments. A bill reference is unique per supplier contact, not across all suppliers. A £1,000 bill paid £300 leaves £700 outstanding and records only £300 of cash out. Matching an existing payment never records cash again; one payment cannot be split between bills. Overpayments and payments before the bill's issue date are rejected. Archive/rename of a supplier does not prevent paying its existing bills.

If a genuine receipt or outgoing payment was linked to the wrong document, open that invoice's or bill's **Payments** history and choose **Unmatch** with a reason. This removes only the allocation: the document's outstanding amount increases, but the original transaction, amount, date, account, category, cash totals, and bank reconciliation remain unchanged. The movement can then be matched to the correct document using **Match existing receipt/payment**. Reconciled movements can be unmatched without reopening their bank statements. Voided movements cannot be unmatched. The original document's payment history retains the correction, amount, timestamp, reason, and API attribution even after the movement is matched elsewhere.

Unmatching uses `POST /api/invoices/{id}/unmatch` or `POST /api/bills/{id}/unmatch`, with `transaction_id`, the transaction's current `allocation_version` as `version`, and a client-generated UUID `request_id` in the query string; the form body contains `reason` (1–500 characters). Each match/unmatch increments the allocation version, so stale dialogs cannot remove a later allocation, even if the payment was rematched to the same document. Reuse the same request ID and fields to retry an unmatch: the saved audit record is returned without touching any later allocation. Changed fields return a conflict. Correction history is available from `GET /api/unmatches`.

Invoice and bill payment API requests require `amount`, `paid_on`, and `account_id` form fields, optional `category_id`, plus a client-generated UUID in the `request_id` query parameter. Reuse that ID with identical fields when retrying the same payment attempt; use a new ID for each separate instalment, even if its amount, account, and date are identical. Invoice and bill payments share this request-ID namespace: an ID cannot pay both an invoice and a bill. Reusing an ID with different fields, after its payment was voided, or after its allocation was unmatched returns a conflict. After unmatching, use the existing transaction's matching workflow rather than recording the same cash again; replaying the original payment request never restores an allocation, even after rematching to its original document.

Manual transaction and transfer creation also require a client-generated UUID in the `request_id` query parameter. Reuse it with identical form fields after a lost response; an identical retry returns the existing record, while changed fields or a voided record return a conflict. Use a new UUID for each distinct movement. These keys are scoped separately to manual transactions, transfers, and document payments, so matching a manual movement does not prevent retrying its original creation request. The Banking forms retain the same UUID while their dialog remains open.

Use **Void** in Money in / out to correct an incorrect transaction, with a required reason. The original amount, date, description, invoice/bill link, creation attribution, and void attribution remain available in the cashbook/API history. Voiding a linked payment increases its invoice's or bill's outstanding amount by exactly that payment, leaving other payments in place. Voiding is final; enter a corrected transaction separately. Record genuine refunds as new cash movements rather than voiding the original payment.

**Contacts** provides a searchable customer/supplier table with optional email, tax ID, and billing address. New invoices require an active customer/both contact; new bills require an active supplier/both contact. Each document retains its contact ID and a snapshot of the name, email, tax ID, and billing address at registration. Later contact edits or archives do not rewrite those snapshots. Archived contacts remain searchable and can be restored from their row menu.

Create simple cash categories such as Sales, Rent, Loans, or Owner funds in **Settings**. Transactions and invoice/bill payments may be categorized at creation; missing or blank `category_id` means **Uncategorized**. Use **Categorize** in Banking to assign or clear a category later, including on reconciled movements, without changing cash or settlement. The API is `POST /api/transactions/{id}/category` with optional `category_id`; voided movements cannot be categorized. Creation requests retain their original category selection separately so later reclassification does not invalidate an identical payment/transaction retry. Categories are labels, not a chart of accounts; Uncategorized is reserved for movements without a category.

**Reports** shows a cash summary with inclusive date filters and an optional account filter. It groups actual non-voided external movements by their current category and shows the underlying movements. Opening balances, internal transfers, unpaid invoices/bills, and voided movements are excluded. Changing a category updates historical-period summaries; reports are not frozen accounting statements. **Export CSV** downloads the category totals and grand total for the applied filters, with exact two-place amounts and spreadsheet-safe labels. API endpoints are `GET /api/reports/cash` and `GET /api/reports/cash.csv`, with optional `from_date`, `to_date`, and `account_id` query parameters. Cash movement is not accrual profit, a balance sheet, or a tax return.

Use one bookkeeping currency for all amounts, with up to two decimal places. Tax calculations, invoice generation, and double-entry accounting are not implemented. Accounting, Taxes, and Documents remain placeholders. Purchase orders, inventory, and other ERP workflows are out of scope.

<br />

## Migrate changes

MVP migration history is collapsed into the initial revision `2921f2a4392d`, including contact-linked documents, supplier bills, cash categories, unique creation request IDs, bank reconciliation, and versioned allocation correction history. Historical schema upgrades are not supported. Use a fresh database for this schema; an existing database stamped with the same revision will not receive the collapsed changes automatically. Back up any data before replacing a development database. External clients must supply `request_id` for manual transaction, transfer, and invoice/bill-payment creation.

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
