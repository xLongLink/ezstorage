from uuid import UUID
from typing import cast
from datetime import UTC, datetime
from blackhole import models, schemas, database, exceptions
from sqlalchemy import select, update
from sqlalchemy.engine import CursorResult


async def create_account(ledger: database.LedgerSession, config: schemas.AccountConfig) -> schemas.Account:
    """Validate account hierarchy and stage a ledger-local account."""
    if config.parent_id is not None:
        result = await ledger.session.execute(
            select(models.Account.id, models.Account.postable, models.Account.kind, models.Account.active).where(
                models.Account.ledger_id == ledger.ledger_id, models.Account.id == config.parent_id
            )
        )
        parent = result.one_or_none()
        if parent is None or parent.id == config.id:
            raise exceptions.AccountingError("Parent must exist in the same ledger")
        if parent.postable or parent.kind != config.kind or not parent.active:
            raise exceptions.AccountingError("Parent must be active, non-postable, and of the same class")
    # Parents are existing accounts and cannot be reassigned, so cycles cannot form.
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


async def create_period(ledger: database.LedgerSession, config: schemas.PeriodConfig) -> schemas.Period:
    """Stage an accounting period after rejecting overlapping dates."""
    overlaps = await ledger.session.scalar(
        select(
            select(models.Period.id)
            .where(models.Period.ledger_id == ledger.ledger_id, models.Period.start <= config.end, models.Period.end >= config.start)
            .exists()
        )
    )
    if overlaps:
        raise exceptions.AccountingError("Accounting periods cannot overlap")
    period = models.Period(ledger_id=ledger.ledger_id, closed_at=None, closed_by=None, **config.model_dump())
    ledger.session.add(period)
    return schemas.Period.model_validate(period)


async def close_period(ledger: database.LedgerSession, period_id: UUID) -> schemas.Period:
    """Preserve the first closing actor and time when locking a period."""
    result = await ledger.session.scalars(
        select(models.Period)
        .where(models.Period.ledger_id == ledger.ledger_id, models.Period.id == period_id)
        .execution_options(populate_existing=True)
    )
    period = result.one_or_none()
    if period is None:
        raise exceptions.AccountingError("Period not found")
    if period.closed_at is None:
        period.closed_at = datetime.now(UTC)
        period.closed_by = ledger.actor
    return schemas.Period.model_validate(period)
