from typing import Annotated
from fastapi import Form
from longlink import Context, APIRouter
from sqlmodel import col, select
from src.models.transactions import Transaction
from src.schemas.transactions import Cashbook, TransactionRead, TransactionCreate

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
    total_in = sum(entry.amount_cents for entry in entries if entry.direction == "in")
    total_out = sum(entry.amount_cents for entry in entries if entry.direction == "out")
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

    transaction = Transaction(
        date=data.date,
        direction=data.direction,
        description=data.description,
        amount_cents=int(data.amount * 100),
    )
    ctx.database.add(transaction)
    await ctx.database.commit()
    return transaction
