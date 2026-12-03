from uuid import UUID
from typing import Annotated
from fastapi import Form, HTTPException
from datetime import UTC, datetime
from longlink import Context, APIRouter
from sqlmodel import col, select
from src.utils import dates
from src.services import reconciliations
from sqlalchemy.exc import IntegrityError
from collections.abc import Sequence
from src.models.transfers import Transfer
from src.models.transactions import Transaction
from src.models.reconciliations import Reconciliation
from src.schemas.reconciliations import (
    ReconciliationRead,
    ReconciliationVoid,
    ReconciliationCreate,
)
from src.models.reconciliationitems import ReconciliationItem

router = APIRouter(prefix="/api/reconciliations")


async def read_statement(ctx: Context, statement: Reconciliation) -> ReconciliationRead:
    """Include retained selections without duplicating them on the statement."""

    result = await ctx.database.exec(
        select(ReconciliationItem).where(
            ReconciliationItem.reconciliation_id == statement.id
        )
    )
    items = result.all()
    return ReconciliationRead.model_validate(statement).model_copy(
        update={
            "transfer_ids": sorted(
                item.transfer_id for item in items if item.transfer_id is not None
            ),
            "transaction_ids": sorted(
                item.transaction_id for item in items if item.transaction_id is not None
            ),
        }
    )


@router.get("", response_model=list[ReconciliationRead])
async def reconciliations_get_endpoint(ctx: Context) -> Sequence[ReconciliationRead]:
    """List statement checks, including reopened history and original selections."""

    result = await ctx.database.exec(
        select(Reconciliation).order_by(
            col(Reconciliation.date).desc(), col(Reconciliation.id).desc()
        )
    )
    statements = result.all()
    result = await ctx.database.exec(
        select(ReconciliationItem).where(
            col(ReconciliationItem.reconciliation_id).in_(
                [statement.id for statement in statements]
            )
        )
    )
    items = result.all()
    records = {
        statement.id: ReconciliationRead.model_validate(statement)
        for statement in statements
    }
    for item in items:
        record = records[item.reconciliation_id]
        if item.transaction_id is not None:
            record.transaction_ids.append(item.transaction_id)
        if item.transfer_id is not None:
            record.transfer_ids.append(item.transfer_id)
    return list(records.values())


@router.post("", response_model=ReconciliationRead, status_code=201)
async def reconciliation_post_endpoint(
    request_id: UUID, data: Annotated[ReconciliationCreate, Form()], ctx: Context
) -> ReconciliationRead:
    """Complete one balanced statement without changing recorded cash."""

    dates.validate_completed_date(data.date)
    account = await reconciliations.lock_account(ctx.database, data.account_id)
    result = await ctx.database.exec(
        select(Reconciliation).where(Reconciliation.request_id == request_id)
    )
    existing = result.one_or_none()
    closing_cents = int(data.closing * 100)
    if existing is not None:
        record = await read_statement(ctx, existing)
        if (
            record.account_id != data.account_id
            or record.date != data.date
            or record.closing_cents != closing_cents
            or record.transfer_ids != data.transfer_ids
            or record.transaction_ids != data.transaction_ids
            or record.voided_at is not None
        ):
            raise HTTPException(
                status_code=409, detail="Reconciliation request ID already used"
            )
        return record

    latest = await reconciliations.latest_statement(ctx.database, data.account_id)
    if latest is not None and data.date <= latest.date:
        raise HTTPException(
            status_code=422, detail="Statement date must follow the last reconciliation"
        )
    opening_cents = (
        latest.closing_cents if latest is not None else account.opening_cents
    )
    result = await ctx.database.exec(
        select(Transaction).where(col(Transaction.id).in_(data.transaction_ids))
    )
    transactions = result.all()
    result = await ctx.database.exec(
        select(Transfer).where(col(Transfer.id).in_(data.transfer_ids))
    )
    transfers = result.all()
    if len(transactions) != len(data.transaction_ids) or len(transfers) != len(
        data.transfer_ids
    ):
        raise HTTPException(status_code=404, detail="Selected movement not found")
    if any(
        movement.account_id != data.account_id
        or movement.voided_at is not None
        or movement.date > data.date
        for movement in transactions
    ) or any(
        data.account_id not in (movement.source_id, movement.destination_id)
        or movement.voided_at is not None
        or movement.date > data.date
        for movement in transfers
    ):
        raise HTTPException(
            status_code=422,
            detail="Select non-voided movements on this account dated by the statement",
        )
    result = await ctx.database.exec(
        select(ReconciliationItem.id)
        .join(Reconciliation)
        .where(
            Reconciliation.account_id == data.account_id,
            col(Reconciliation.voided_at).is_(None),
            col(ReconciliationItem.transaction_id).in_(data.transaction_ids)
            | col(ReconciliationItem.transfer_id).in_(data.transfer_ids),
        )
        .limit(1)
    )
    if result.one_or_none() is not None:
        raise HTTPException(
            status_code=409, detail="Selected movement already reconciled"
        )

    cleared_cents = sum(
        movement.amount_cents if movement.direction == "in" else -movement.amount_cents
        for movement in transactions
    ) + sum(
        -movement.amount_cents
        if movement.source_id == data.account_id
        else movement.amount_cents
        for movement in transfers
    )
    difference_cents = closing_cents - opening_cents - cleared_cents
    if difference_cents != 0:
        raise HTTPException(
            status_code=422,
            detail=f"Reconciliation difference must be zero ({difference_cents} cents remaining)",
        )
    statement = Reconciliation(
        date=data.date,
        account_id=data.account_id,
        request_id=request_id,
        closing_cents=closing_cents,
        opening_cents=opening_cents,
    )
    ctx.database.add(statement)
    try:
        await ctx.database.flush()
        assert statement.id is not None
        for movement in transactions:
            item = ReconciliationItem(
                reconciliation_id=statement.id, transaction_id=movement.id
            )
            ctx.database.add(item)
        for movement in transfers:
            item = ReconciliationItem(
                reconciliation_id=statement.id, transfer_id=movement.id
            )
            ctx.database.add(item)
        await ctx.database.commit()
    except IntegrityError:
        await ctx.database.rollback()
        result = await ctx.database.exec(
            select(Reconciliation).where(Reconciliation.request_id == request_id)
        )
        if result.one_or_none() is None:
            raise
        raise HTTPException(
            status_code=409, detail="Reconciliation request ID already used"
        ) from None
    return await read_statement(ctx, statement)


@router.post("/{reconciliation_id}/void", response_model=ReconciliationRead)
async def reconciliation_void_endpoint(
    reconciliation_id: int, data: Annotated[ReconciliationVoid, Form()], ctx: Context
) -> ReconciliationRead:
    """Reopen only the latest statement, retaining its movements and audit trail."""

    statement = await ctx.database.get(Reconciliation, reconciliation_id)
    if statement is None:
        raise HTTPException(status_code=404, detail="Reconciliation not found")
    await reconciliations.lock_account(ctx.database, statement.account_id)
    await ctx.database.refresh(statement)
    if statement.voided_at is not None:
        if statement.void_reason != data.reason:
            raise HTTPException(
                status_code=409, detail="Reconciliation already reopened"
            )
        return await read_statement(ctx, statement)
    latest = await reconciliations.latest_statement(ctx.database, statement.account_id)
    if latest is None or latest.id != reconciliation_id:
        raise HTTPException(
            status_code=409, detail="Reopen later statements on this account first"
        )
    statement.voided_at = datetime.now(UTC)
    statement.void_reason = data.reason
    await ctx.database.commit()
    return await read_statement(ctx, statement)
