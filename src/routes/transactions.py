from uuid import UUID
from typing import Annotated
from fastapi import Form, HTTPException
from datetime import UTC, datetime
from longlink import Context, APIRouter
from sqlmodel import col, select, update
from src.utils import dates
from src.services import categories, reconciliations
from sqlalchemy.exc import IntegrityError
from src.models.accounts import Account
from src.schemas.categories import CategoryAssign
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
    request_id: UUID, data: Annotated[TransactionCreate, Form()], ctx: Context
) -> Transaction:
    """Record one cash movement without duplicating retries or rounding amounts."""

    dates.validate_completed_date(data.date)
    result = await ctx.database.exec(
        select(Transaction).where(Transaction.creation_request_id == request_id)
    )
    transaction = result.one_or_none()
    amount_cents = int(data.amount * 100)
    if transaction is None:
        account = await ctx.database.get(Account, data.account_id)
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        await categories.validate_category(ctx.database, data.category_id)
        transaction = Transaction(
            date=data.date,
            direction=data.direction,
            account_id=data.account_id,
            category_id=data.category_id,
            description=data.description,
            amount_cents=amount_cents,
            creation_request_id=request_id,
            initial_category_id=data.category_id,
        )
        ctx.database.add(transaction)
        try:
            await ctx.database.commit()
        except IntegrityError:
            await ctx.database.rollback()
            result = await ctx.database.exec(
                select(Transaction).where(Transaction.creation_request_id == request_id)
            )
            transaction = result.one_or_none()
            if transaction is None:
                raise
    if (
        transaction.date != data.date
        or transaction.direction != data.direction
        or transaction.account_id != data.account_id
        or transaction.description != data.description
        or transaction.amount_cents != amount_cents
        or transaction.initial_category_id != data.category_id
        or transaction.voided_at is not None
    ):
        raise HTTPException(
            status_code=409, detail="Transaction request ID already used"
        )
    return transaction


@router.post("/{transaction_id}/category", response_model=TransactionRead)
async def transaction_category_endpoint(
    transaction_id: int, data: Annotated[CategoryAssign, Form()], ctx: Context
) -> Transaction:
    """Change classification without changing cash, settlement, or reconciliation."""

    transaction = await ctx.database.get(Transaction, transaction_id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    await categories.validate_category(ctx.database, data.category_id)
    result = await ctx.database.exec(
        update(Transaction)
        .where(
            col(Transaction.id) == transaction_id, col(Transaction.voided_at).is_(None)
        )
        .values(id=transaction_id)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(
            status_code=409, detail="Voided movements cannot be categorized"
        )
    await ctx.database.refresh(transaction)
    transaction.category_id = data.category_id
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

    await reconciliations.lock_account(ctx.database, transaction.account_id)
    await reconciliations.ensure_unreconciled(ctx.database, transaction)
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
