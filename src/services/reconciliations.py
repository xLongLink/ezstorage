from fastapi import HTTPException
from sqlmodel import col, select, update
from src.models.accounts import Account
from src.models.transfers import Transfer
from src.models.transactions import Transaction
from src.models.reconciliations import Reconciliation
from sqlmodel.ext.asyncio.session import AsyncSession
from src.models.reconciliationitems import ReconciliationItem


async def lock_account(database: AsyncSession, account_id: int) -> Account:
    """Serialize statement completion, reopening, and cash voids for an account."""

    result = await database.exec(
        update(Account)
        .where(col(Account.id) == account_id)
        .values(id=account_id)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Account not found")
    account = await database.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


async def latest_statement(
    database: AsyncSession, account_id: int
) -> Reconciliation | None:
    """Find the last active statement after the caller has locked its account."""

    result = await database.exec(
        select(Reconciliation)
        .where(
            Reconciliation.account_id == account_id,
            col(Reconciliation.voided_at).is_(None),
        )
        .order_by(col(Reconciliation.date).desc())
        .limit(1)
    )
    return result.one_or_none()


async def ensure_unreconciled(
    database: AsyncSession, movement: Transaction | Transfer
) -> None:
    """Keep reconciled cash intact until the affected statements are reopened."""

    condition = (
        ReconciliationItem.transaction_id == movement.id
        if isinstance(movement, Transaction)
        else ReconciliationItem.transfer_id == movement.id
    )
    result = await database.exec(
        select(ReconciliationItem.id)
        .join(Reconciliation)
        .where(condition, col(Reconciliation.voided_at).is_(None))
        .limit(1)
    )
    if result.one_or_none() is not None:
        raise HTTPException(
            status_code=409,
            detail="Reopen the reconciled statements before voiding this movement",
        )
