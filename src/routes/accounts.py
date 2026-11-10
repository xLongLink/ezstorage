from typing import Annotated
from fastapi import Form, HTTPException
from longlink import Context, APIRouter
from sqlmodel import col, select
from sqlalchemy import case, func, union_all
from sqlalchemy.exc import IntegrityError
from collections.abc import Sequence
from src.models.accounts import Account
from src.models.transfers import Transfer
from src.schemas.accounts import AccountRead, AccountCreate
from src.models.transactions import Transaction

router = APIRouter(prefix="/api/accounts")


@router.get("", response_model=list[AccountRead])
async def accounts_get_endpoint(ctx: Context) -> Sequence[AccountRead]:
    """Derive account balances from one consistent snapshot of active movements."""

    movements = union_all(
        select(
            col(Transaction.account_id).label("account_id"),
            case(
                (col(Transaction.direction) == "in", col(Transaction.amount_cents)),
                else_=-col(Transaction.amount_cents),
            ).label("amount_cents"),
        ).where(col(Transaction.voided_at).is_(None)),
        select(
            col(Transfer.source_id).label("account_id"),
            (-col(Transfer.amount_cents)).label("amount_cents"),
        ).where(col(Transfer.voided_at).is_(None)),
        select(
            col(Transfer.destination_id).label("account_id"),
            col(Transfer.amount_cents).label("amount_cents"),
        ).where(col(Transfer.voided_at).is_(None)),
    ).subquery()
    result = await ctx.database.exec(
        select(
            Account,
            col(Account.opening_cents)
            + func.coalesce(func.sum(movements.c.amount_cents), 0),
        )
        .outerjoin(movements, col(Account.id) == movements.c.account_id)
        .group_by(col(Account.id))
        .order_by(col(Account.name), col(Account.id))
    )
    rows = result.all()
    return [
        AccountRead.model_validate(account).model_copy(
            update={"balance_cents": int(balance)}
        )
        for account, balance in rows
    ]


@router.post("", response_model=AccountRead, status_code=201)
async def account_post_endpoint(
    data: Annotated[AccountCreate, Form()], ctx: Context
) -> AccountRead:
    """Create a named account without treating its opening balance as income."""

    account = Account(name=data.name, opening_cents=int(data.opening * 100))
    ctx.database.add(account)
    try:
        await ctx.database.commit()
    except IntegrityError:
        await ctx.database.rollback()
        raise HTTPException(
            status_code=409, detail="Account name already exists"
        ) from None
    return AccountRead.model_validate(account).model_copy(
        update={"balance_cents": account.opening_cents}
    )
