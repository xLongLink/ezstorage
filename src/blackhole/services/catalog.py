from uuid import UUID
from typing import cast
from blackhole import models, schemas, database, exceptions
from sqlalchemy import update
from sqlalchemy.engine import CursorResult


async def create_account(ledger: database.LedgerSession, config: schemas.AccountConfig) -> schemas.Account:
    """Stage a flat ledger-local account."""
    account = models.Account(ledger_id=ledger.ledger_id, active=True, **config.model_dump())
    ledger.session.add(account)
    return schemas.Account.model_validate(account)


async def set_account_active(ledger: database.LedgerSession, account_id: UUID, *, active: bool) -> None:
    """Change posting eligibility while preserving account structure."""
    result = await ledger.session.execute(
        update(models.Account)
        .where(models.Account.ledger_id == ledger.ledger_id, models.Account.id == account_id)
        .values(active=active)
        .execution_options(synchronize_session="fetch")
    )
    if cast(CursorResult, result).rowcount == 0:
        raise exceptions.AccountingError("Account not found")
