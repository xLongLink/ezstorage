from typing import Annotated
from fastapi import Form, HTTPException
from datetime import UTC, datetime
from longlink import Context, APIRouter
from sqlmodel import col, select, update
from src.models.accounts import Account
from src.models.transactions import Transaction
from src.schemas.transactions import (
    Cashbook,
    TransactionRead,
    TransactionVoid,
    TransactionCreate,
)

router = APIRouter(prefix="/api/transactions")


@router.get("", response_model=Cashbook)
async def cashbook_get_endpoint(ctx: Context) -> Cashbook:
    """List cash movements with exact cash-in, cash-out, and net totals."""

    result = await ctx.database.exec(
        select(Transaction).order_by(
            col(Transaction.date).desc(), col(Transaction.id).desc()
        )
    )
    entries = result.all()
    total_in = sum(
        entry.amount_cents
        for entry in entries
        if entry.direction == "in" and entry.voided_at is None
    )
    total_out = sum(
        entry.amount_cents
        for entry in entries
        if entry.direction == "out" and entry.voided_at is None
    )
    return Cashbook(
        entries=[TransactionRead.model_validate(entry) for entry in entries],
        total_in_cents=total_in,
        total_out_cents=total_out,
        net_cents=total_in - total_out,
    )


@router.post("", response_model=TransactionRead, status_code=201)
async def transaction_post_endpoint(
    data: Annotated[TransactionCreate, Form()], ctx: Context
) -> Transaction:
    """Record one cash movement without rounding the submitted amount."""

    account = await ctx.database.get(Account, data.account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    transaction = Transaction(
        date=data.date,
        direction=data.direction,
        account_id=data.account_id,
        description=data.description,
        amount_cents=int(data.amount * 100),
    )
    ctx.database.add(transaction)
    await ctx.database.commit()
    return transaction


@router.post("/{transaction_id}/void", response_model=TransactionRead)
async def transaction_void_endpoint(
    transaction_id: int, data: Annotated[TransactionVoid, Form()], ctx: Context
) -> Transaction:
    """Void an incorrect cash movement while retaining its original details."""

    transaction = await ctx.database.get(Transaction, transaction_id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if transaction.voided_at is not None:
        if transaction.void_reason != data.reason:
            raise HTTPException(status_code=409, detail="Transaction already voided")
        return transaction

    voided_at = datetime.now(UTC)
    # Claim the transition before the audited ORM flush, preserving the first reason.
    result = await ctx.database.exec(
        update(Transaction)
        .where(
            col(Transaction.id) == transaction_id, col(Transaction.voided_at).is_(None)
        )
        .values(voided_at=voided_at)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(status_code=409, detail="Transaction already voided")
    transaction.voided_at = voided_at
    transaction.void_reason = data.reason
    await ctx.database.commit()
    await ctx.database.refresh(transaction)
    return transaction
