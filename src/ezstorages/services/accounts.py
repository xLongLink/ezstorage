from uuid import UUID, uuid4
from sqlmodel import col
from ezstorages import models, schemas
from sqlalchemy import func, select
from sqlalchemy.orm import Session

_ACCOUNT_ERROR = "Account must belong to this ledger"


def require_source(source_id: UUID, *accounts: schemas.Account) -> None:
    """Reject detached accounts from another ledger.

    Raises:
        ValueError: An account has a different source.

    """
    if any(account.source_id != source_id for account in accounts):
        raise ValueError(_ACCOUNT_ERROR)


def require_accounts(session: Session, requested: set[UUID]) -> None:
    """Check the distinct account IDs used by a posting or balance query.

    Raises:
        ValueError: An account is missing from this ledger.

    """
    count = session.scalar(select(func.count()).select_from(models.Account).where(col(models.Account.id).in_(requested)))
    if count != len(requested):
        raise ValueError(_ACCOUNT_ERROR)


def create(session: Session, source_id: UUID, *, code: str, name: str | None, account_id: UUID | None) -> schemas.Account:
    """Add a validated account to the session.

    Returns:
        The account with its ledger provenance.

    """
    account = schemas.Account(
        id=account_id if account_id is not None else uuid4(),
        source_id=source_id,
        code=code,
        name=name,
    )
    session.add(models.Account(id=account.id, code=account.code, name=account.name))
    return account


def chart(session: Session, source_id: UUID) -> tuple[schemas.Account, ...]:
    """Read the ledger's chart.

    Returns:
        All accounts in code order.

    """
    query = select(col(models.Account.id), col(models.Account.code), col(models.Account.name)).order_by(col(models.Account.code))
    accounts = session.execute(query)
    return tuple(schemas.Account(source_id=source_id, **row) for row in accounts.mappings())
