from typing import Annotated
from fastapi import Form, HTTPException
from longlink import Context, APIRouter
from sqlmodel import col, select
from sqlalchemy.exc import IntegrityError
from collections.abc import Sequence
from src.models.invoices import Invoice
from src.schemas.invoices import InvoiceRead, InvoiceCreate, PaymentCreate
from src.models.transactions import Transaction
from src.schemas.transactions import TransactionRead

router = APIRouter(prefix="/api/invoices")


@router.get("", response_model=list[InvoiceRead])
async def invoices_get_endpoint(ctx: Context) -> Sequence[InvoiceRead]:
    """List invoices with payment status derived from their cash transaction."""

    result = await ctx.database.exec(
        select(Invoice, col(Transaction.date))
        .outerjoin(Transaction, col(Transaction.invoice_id) == col(Invoice.id))
        .order_by(col(Invoice.issued_on).desc(), col(Invoice.id).desc())
    )
    rows = result.all()
    return [
        InvoiceRead.model_validate(invoice).model_copy(update={"paid_on": paid_on})
        for invoice, paid_on in rows
    ]


@router.post("", response_model=InvoiceRead, status_code=201)
async def invoice_post_endpoint(
    data: Annotated[InvoiceCreate, Form()], ctx: Context
) -> Invoice:
    """Register a uniquely numbered customer invoice without recording cash."""

    invoice = Invoice(
        number=data.number,
        due_on=data.due_on,
        customer=data.customer,
        issued_on=data.issued_on,
        amount_cents=int(data.amount * 100),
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
    invoice_id: int, data: Annotated[PaymentCreate, Form()], ctx: Context
) -> Transaction:
    """Record a full payment once, including when a request is retried."""

    invoice = await ctx.database.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if data.paid_on < invoice.issued_on:
        raise HTTPException(
            status_code=422, detail="Payment cannot precede the issue date"
        )

    result = await ctx.database.exec(
        select(Transaction).where(Transaction.invoice_id == invoice_id)
    )
    existing = result.one_or_none()
    if existing is not None:
        return existing

    transaction = Transaction(
        date=data.paid_on,
        direction="in",
        invoice_id=invoice_id,
        description=f"Invoice {invoice.number} — {invoice.customer}"[:255],
        amount_cents=invoice.amount_cents,
    )
    ctx.database.add(transaction)
    try:
        await ctx.database.commit()
    except IntegrityError:
        await ctx.database.rollback()
        result = await ctx.database.exec(
            select(Transaction).where(Transaction.invoice_id == invoice_id)
        )
        existing = result.one_or_none()
        if existing is None:
            raise
        return existing
    return transaction
