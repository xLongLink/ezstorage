from uuid import UUID
from typing import Annotated
from fastapi import Form, Path, Query, HTTPException
from longlink import Context, APIRouter
from sqlmodel import col, select, update
from src.utils import dates
from sqlalchemy import func
from src.services import bills, unmatches, categories
from sqlalchemy.exc import IntegrityError
from collections.abc import Sequence
from src.models.bills import Bill
from src.schemas.bills import BillRead, BillCreate, PaymentMatch, PaymentCreate
from src.models.accounts import Account
from src.models.contacts import Contact
from src.models.unmatches import Unmatch
from src.schemas.unmatches import UnmatchRead, UnmatchCreate
from src.models.transactions import Transaction
from src.schemas.transactions import TransactionRead

router = APIRouter(prefix="/api/bills")


@router.get("", response_model=list[BillRead])
async def bills_get_endpoint(ctx: Context) -> Sequence[BillRead]:
    """List bills with active outgoing payment totals and settlement dates."""

    result = await ctx.database.exec(
        select(
            Bill,
            func.coalesce(func.sum(col(Transaction.amount_cents)), 0),
            func.max(col(Transaction.date)),
        )
        .outerjoin(
            Transaction,
            (col(Transaction.bill_id) == col(Bill.id))
            & (col(Transaction.direction) == "out")
            & col(Transaction.voided_at).is_(None),
        )
        .group_by(col(Bill.id))
        .order_by(col(Bill.issued_on).desc(), col(Bill.id).desc())
    )
    rows = result.all()
    return [
        BillRead.model_validate(bill).model_copy(
            update={
                "paid_cents": int(paid),
                "paid_on": paid_on if int(paid) == bill.amount_cents else None,
            }
        )
        for bill, paid, paid_on in rows
    ]


@router.post("", response_model=BillRead, status_code=201)
async def bill_post_endpoint(data: Annotated[BillCreate, Form()], ctx: Context) -> Bill:
    """Register a supplier bill without changing cash."""

    contact = await ctx.database.get(Contact, data.contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    if contact.archived_at is not None or contact.role not in ("supplier", "both"):
        raise HTTPException(status_code=422, detail="Select an active supplier contact")
    bill = Bill(
        number=data.number,
        due_on=data.due_on,
        supplier=contact.name,
        issued_on=data.issued_on,
        contact_id=data.contact_id,
        amount_cents=int(data.amount * 100),
        email=contact.email,
        tax_id=contact.tax_id,
        billing_address=contact.billing_address,
    )
    ctx.database.add(bill)
    try:
        await ctx.database.commit()
    except IntegrityError:
        await ctx.database.rollback()
        result = await ctx.database.exec(
            select(Bill).where(
                Bill.contact_id == data.contact_id, Bill.number == data.number
            )
        )
        existing = result.one_or_none()
        if existing is None:
            raise
        raise HTTPException(
            status_code=409,
            detail="Bill reference already registered for this supplier",
        ) from None
    return bill


@router.post("/{bill_id}/payment", response_model=TransactionRead)
async def payment_post_endpoint(
    bill_id: int, request_id: UUID, data: Annotated[PaymentCreate, Form()], ctx: Context
) -> Transaction:
    """Record one outgoing payment without overpaying or duplicating retries."""

    dates.validate_completed_date(data.paid_on)
    bill = await bills.lock_bill(ctx.database, bill_id)
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found")
    result = await ctx.database.exec(
        select(Transaction).where(Transaction.request_id == request_id)
    )
    existing = result.one_or_none()
    amount_cents = int(data.amount * 100)
    if existing is not None:
        if (
            existing.bill_id != bill_id
            or existing.allocation_version != 1
            or existing.invoice_id is not None
            or existing.direction != "out"
            or existing.account_id != data.account_id
            or existing.date != data.paid_on
            or existing.amount_cents != amount_cents
            or existing.initial_category_id != data.category_id
            or existing.voided_at is not None
        ):
            raise HTTPException(
                status_code=409, detail="Payment request ID already used"
            )
        return existing

    if data.paid_on < bill.issued_on:
        raise HTTPException(
            status_code=422, detail="Payment cannot precede the issue date"
        )
    account = await ctx.database.get(Account, data.account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    await categories.validate_category(ctx.database, data.category_id)
    outstanding = await bills.outstanding_cents(ctx.database, bill)
    if amount_cents > outstanding:
        raise HTTPException(
            status_code=422, detail="Payment exceeds the outstanding amount"
        )
    transaction = Transaction(
        date=data.paid_on,
        direction="out",
        bill_id=bill_id,
        account_id=data.account_id,
        request_id=request_id,
        category_id=data.category_id,
        initial_category_id=data.category_id,
        allocation_version=1,
        description=f"Bill {bill.number} — {bill.supplier}"[:255],
        amount_cents=amount_cents,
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


@router.post("/{bill_id}/match", response_model=TransactionRead)
async def payment_match_endpoint(
    bill_id: int, data: Annotated[PaymentMatch, Form()], ctx: Context
) -> Transaction:
    """Match an existing outgoing movement without recording more cash."""

    bill = await bills.lock_bill(ctx.database, bill_id)
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found")
    transaction = await ctx.database.get(Transaction, data.transaction_id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if transaction.voided_at is not None:
        raise HTTPException(status_code=409, detail="Voided payments cannot be matched")
    if transaction.bill_id is not None or transaction.invoice_id is not None:
        raise HTTPException(status_code=409, detail="Payment already matched")
    if transaction.direction != "out":
        raise HTTPException(
            status_code=422, detail="Only outgoing payments can be matched"
        )
    dates.validate_completed_date(transaction.date)
    if transaction.date < bill.issued_on:
        raise HTTPException(
            status_code=422, detail="Payment cannot precede the issue date"
        )
    outstanding = await bills.outstanding_cents(ctx.database, bill)
    if transaction.amount_cents > outstanding:
        raise HTTPException(
            status_code=422, detail="Payment exceeds the outstanding amount"
        )
    result = await ctx.database.exec(
        update(Transaction)
        .where(
            col(Transaction.id) == data.transaction_id,
            col(Transaction.bill_id).is_(None),
            col(Transaction.invoice_id).is_(None),
            col(Transaction.voided_at).is_(None),
        )
        .values(id=data.transaction_id)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(status_code=409, detail="Payment already matched or voided")
    await ctx.database.refresh(transaction)
    transaction.bill_id = bill_id
    transaction.allocation_version += 1
    await ctx.database.commit()
    return transaction


@router.post("/{bill_id}/unmatch", response_model=UnmatchRead)
async def payment_unmatch_endpoint(
    bill_id: Annotated[int, Path(gt=0, le=2**31 - 1)],
    request_id: UUID,
    transaction_id: Annotated[int, Query(gt=0, le=2**31 - 1)],
    version: Annotated[int, Query(gt=0, le=2**31 - 1)],
    data: Annotated[UnmatchCreate, Form()],
    ctx: Context,
) -> Unmatch:
    """Correct a bill allocation without voiding the genuine outgoing payment."""

    bill = await bills.lock_bill(ctx.database, bill_id)
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found")
    return await unmatches.release_allocation(
        ctx.database, bill, request_id, transaction_id, version, data.reason
    )
