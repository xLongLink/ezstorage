from typing import Annotated
from fastapi import Form, HTTPException
from datetime import UTC, datetime
from longlink import Context, APIRouter
from sqlmodel import col, select, update
from collections.abc import Sequence
from src.models.accounts import Account
from src.models.transfers import Transfer
from src.schemas.transfers import TransferRead, TransferVoid, TransferCreate

router = APIRouter(prefix="/api/transfers")


@router.get("", response_model=list[TransferRead])
async def transfers_get_endpoint(ctx: Context) -> Sequence[Transfer]:
    """List internal transfers, including voided records."""

    result = await ctx.database.exec(
        select(Transfer).order_by(col(Transfer.date).desc(), col(Transfer.id).desc())
    )
    entries = result.all()
    return entries


@router.post("", response_model=TransferRead, status_code=201)
async def transfer_post_endpoint(
    data: Annotated[TransferCreate, Form()], ctx: Context
) -> Transfer:
    """Record both account effects as one indivisible transfer."""

    result = await ctx.database.exec(
        select(Account).where(
            col(Account.id).in_([data.source_id, data.destination_id])
        )
    )
    accounts = result.all()
    if len(accounts) != 2:
        raise HTTPException(
            status_code=404, detail="Source or destination account not found"
        )
    transfer = Transfer(
        date=data.date,
        source_id=data.source_id,
        description=data.description,
        amount_cents=int(data.amount * 100),
        destination_id=data.destination_id,
    )
    ctx.database.add(transfer)
    await ctx.database.commit()
    return transfer


@router.post("/{transfer_id}/void", response_model=TransferRead)
async def transfer_void_endpoint(
    transfer_id: int, data: Annotated[TransferVoid, Form()], ctx: Context
) -> Transfer:
    """Void the whole transfer, preserving its first reason and audit history."""

    transfer = await ctx.database.get(Transfer, transfer_id)
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if transfer.voided_at is not None:
        if transfer.void_reason != data.reason:
            raise HTTPException(status_code=409, detail="Transfer already voided")
        return transfer

    voided_at = datetime.now(UTC)
    result = await ctx.database.exec(
        update(Transfer)
        .where(col(Transfer.id) == transfer_id, col(Transfer.voided_at).is_(None))
        .values(voided_at=voided_at)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(status_code=409, detail="Transfer already voided")
    transfer.voided_at = voided_at
    transfer.void_reason = data.reason
    await ctx.database.commit()
    await ctx.database.refresh(transfer)
    return transfer
