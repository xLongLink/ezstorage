from uuid import UUID
from typing import Annotated
from fastapi import Form, Path, Query, HTTPException
from longlink import Context, APIRouter
from sqlmodel import col, select, update
from src.utils import dates
from sqlalchemy import func
from src.services import payments, unmatches, categories
from sqlalchemy.exc import IntegrityError
from collections.abc import Sequence
from src.models.accounts import Account
from src.models.contacts import Contact
from src.models.invoices import Invoice
from src.models.unmatches import Unmatch
from src.schemas.invoices import InvoiceRead, PaymentMatch, InvoiceCreate, PaymentCreate
from src.schemas.unmatches import UnmatchRead, UnmatchCreate
from src.models.transactions import Transaction
from src.schemas.transactions import TransactionRead

router = APIRouter(prefix="/api/invoices")


@router.get("", response_model=list[InvoiceRead])
async def invoices_get_endpoint(ctx: Context) -> Sequence[InvoiceRead]:
    """List invoices with aggregate payment totals and settlement dates."""

    result = await ctx.database.exec(
        select(
            Invoice,
            func.coalesce(func.sum(col(Transaction.amount_cents)), 0),
            func.max(col(Transaction.date)),
        )
        .outerjoin(
            Transaction,
            (col(Transaction.invoice_id) == col(Invoice.id))
            & col(Transaction.voided_at).is_(None),
        )
        .group_by(col(Invoice.id))
        .order_by(col(Invoice.issued_on).desc(), col(Invoice.id).desc())
    )
    rows = result.all()
    return [
        InvoiceRead.model_validate(invoice).model_copy(
            update={
                "paid_cents": int(paid),
                "paid_on": paid_on if int(paid) == invoice.amount_cents else None,
            }
        )
        for invoice, paid, paid_on in rows
    ]


@router.post("", response_model=InvoiceRead, status_code=201)
async def invoice_post_endpoint(
    data: Annotated[InvoiceCreate, Form()], ctx: Context
) -> Invoice:
    """Register a uniquely numbered customer invoice without recording cash."""

    contact = await ctx.database.get(Contact, data.contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    if contact.archived_at is not None:
        raise HTTPException(
            status_code=422, detail="Archived contacts cannot be invoiced"
        )
    if contact.role not in ("customer", "both"):
        raise HTTPException(status_code=422, detail="Contact must be a customer")

    invoice = Invoice(
        email=contact.email,
        tax_id=contact.tax_id,
        number=data.number,
        due_on=data.due_on,
        customer=contact.name,
        issued_on=data.issued_on,
        contact_id=data.contact_id,
        amount_cents=int(data.amount * 100),
        billing_address=contact.billing_address,
    )
    ctx.database.add(invoice)
    try:
        await ctx.database.commit()
    except IntegrityError:
        await ctx.database.rollback()
        raise HTTPException(
            status_code=409, detail="Invoice number already registered"
        ) from None
    return invoice


@router.post("/{invoice_id}/payment", response_model=TransactionRead)
async def payment_post_endpoint(
    invoice_id: int,
    request_id: UUID,
    data: Annotated[PaymentCreate, Form()],
    ctx: Context,
) -> Transaction:
    """Record one payment attempt without overpaying or duplicating retries."""

    dates.validate_completed_date(data.paid_on)
    invoice = await payments.lock_invoice(ctx.database, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    result = await ctx.database.exec(
        select(Transaction).where(Transaction.request_id == request_id)
    )
    existing = result.one_or_none()
    amount_cents = int(data.amount * 100)
    if existing is not None:
        if (
            existing.invoice_id != invoice_id
            or existing.allocation_version != 1
            or existing.bill_id is not None
            or existing.account_id != data.account_id
            or existing.initial_category_id != data.category_id
            or existing.date != data.paid_on
            or existing.amount_cents != amount_cents
            or existing.voided_at is not None
        ):
            raise HTTPException(
                status_code=409, detail="Payment request ID already used"
            )
        return existing

    await categories.validate_category(ctx.database, data.category_id)
    if data.paid_on < invoice.issued_on:
        raise HTTPException(
            status_code=422, detail="Payment cannot precede the issue date"
        )
    account = await ctx.database.get(Account, data.account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

    outstanding = await payments.outstanding_cents(ctx.database, invoice)
    if amount_cents > outstanding:
        raise HTTPException(
            status_code=422, detail="Payment exceeds the outstanding amount"
        )

    transaction = Transaction(
        date=data.paid_on,
        direction="in",
        account_id=data.account_id,
        invoice_id=invoice_id,
        category_id=data.category_id,
        request_id=request_id,
        description=f"Invoice {invoice.number} — {invoice.customer}"[:255],
        amount_cents=amount_cents,
        initial_category_id=data.category_id,
        allocation_version=1,
    )
    ctx.database.add(transaction)
    try:
        await ctx.database.commit()
    except IntegrityError:
        await ctx.database.rollback()
        result = await ctx.database.exec(
            select(Transaction).where(Transaction.request_id == request_id)
        )
        existing = result.one_or_none()
        if existing is None:
            raise
        raise HTTPException(
            status_code=409, detail="Payment request ID already used"
        ) from None
    return transaction


@router.post("/{invoice_id}/match", response_model=TransactionRead)
async def payment_match_endpoint(
    invoice_id: int, data: Annotated[PaymentMatch, Form()], ctx: Context
) -> Transaction:
    """Match a receipt against the unpaid remainder without recording more cash."""

    invoice = await payments.lock_invoice(ctx.database, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    transaction = await ctx.database.get(Transaction, data.transaction_id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if transaction.voided_at is not None:
        raise HTTPException(status_code=409, detail="Voided receipts cannot be matched")
    if transaction.invoice_id is not None or transaction.bill_id is not None:
        raise HTTPException(status_code=409, detail="Receipt already matched")
    if transaction.direction != "in":
        raise HTTPException(
            status_code=422, detail="Only incoming receipts can be matched"
        )
    dates.validate_completed_date(transaction.date)
    outstanding = await payments.outstanding_cents(ctx.database, invoice)
    if transaction.amount_cents > outstanding:
        raise HTTPException(
            status_code=422, detail="Receipt exceeds the outstanding amount"
        )
    if transaction.date < invoice.issued_on:
        raise HTTPException(
            status_code=422, detail="Payment cannot precede the issue date"
        )

    # Claim the receipt atomically, then flush through Audit for attribution.
    result = await ctx.database.exec(
        update(Transaction)
        .where(
            col(Transaction.id) == data.transaction_id,
            col(Transaction.invoice_id).is_(None),
            col(Transaction.bill_id).is_(None),
            col(Transaction.voided_at).is_(None),
        )
        .values(id=data.transaction_id)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(status_code=409, detail="Receipt already matched or voided")
    await ctx.database.refresh(transaction)
    transaction.invoice_id = invoice_id
    transaction.allocation_version += 1
    await ctx.database.commit()
    return transaction


@router.post("/{invoice_id}/unmatch", response_model=UnmatchRead)
async def payment_unmatch_endpoint(
    invoice_id: Annotated[int, Path(gt=0, le=2**31 - 1)],
    request_id: UUID,
    transaction_id: Annotated[int, Query(gt=0, le=2**31 - 1)],
    version: Annotated[int, Query(gt=0, le=2**31 - 1)],
    data: Annotated[UnmatchCreate, Form()],
    ctx: Context,
) -> Unmatch:
    """Correct an invoice allocation without voiding the genuine receipt."""

    invoice = await payments.lock_invoice(ctx.database, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return await unmatches.release_allocation(
        ctx.database, invoice, request_id, transaction_id, version, data.reason
    )
