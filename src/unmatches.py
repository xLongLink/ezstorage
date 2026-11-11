from uuid import UUID
from fastapi import HTTPException
from sqlmodel import col, select, update
from sqlalchemy.exc import IntegrityError
from src.models.bills import Bill
from src.models.invoices import Invoice
from src.models.unmatches import Unmatch
from src.models.transactions import Transaction
from sqlmodel.ext.asyncio.session import AsyncSession


async def release_allocation(
    database: AsyncSession,
    document: Invoice | Bill,
    request_id: UUID,
    transaction_id: int,
    version: int,
    reason: str,
) -> Unmatch:
    """Remove the expected allocation after the caller locks its document."""

    invoice_id = document.id if isinstance(document, Invoice) else None
    bill_id = document.id if isinstance(document, Bill) else None
    result = await database.exec(
        select(Unmatch).where(Unmatch.request_id == request_id)
    )
    existing = result.one_or_none()
    if existing is not None:
        if (
            existing.invoice_id != invoice_id
            or existing.bill_id != bill_id
            or existing.transaction_id != transaction_id
            or existing.allocation_version != version
            or existing.reason != reason
        ):
            raise HTTPException(
                status_code=409, detail="Unmatch request ID already used"
            )
        return existing

    transaction = await database.get(Transaction, transaction_id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    result = await database.exec(
        update(Transaction)
        .where(
            col(Transaction.id) == transaction_id,
            col(Transaction.invoice_id).is_(None)
            if invoice_id is None
            else col(Transaction.invoice_id) == invoice_id,
            col(Transaction.bill_id).is_(None)
            if bill_id is None
            else col(Transaction.bill_id) == bill_id,
            col(Transaction.direction) == ("in" if invoice_id is not None else "out"),
            col(Transaction.allocation_version) == version,
            col(Transaction.voided_at).is_(None),
        )
        .values(id=transaction_id)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(
            status_code=409,
            detail="Payment allocation changed or was voided; refresh its payment history",
        )
    await database.refresh(transaction)
    transaction.invoice_id = None
    transaction.bill_id = None
    transaction.allocation_version += 1
    correction = Unmatch(
        bill_id=bill_id,
        invoice_id=invoice_id,
        request_id=request_id,
        transaction_id=transaction_id,
        allocation_version=version,
        reason=reason,
    )
    database.add(correction)
    try:
        await database.commit()
    except IntegrityError:
        await database.rollback()
        result = await database.exec(
            select(Unmatch).where(Unmatch.request_id == request_id)
        )
        if result.one_or_none() is None:
            raise
        raise HTTPException(
            status_code=409, detail="Unmatch request ID already used"
        ) from None
    return correction
