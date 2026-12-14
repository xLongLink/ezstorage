from uuid import UUID
from decimal import Decimal
from sqlmodel import col
from ezstorages import money, models, schemas
from sqlalchemy import Select, ColumnElement, select
from sqlalchemy.orm import Session
from ezstorages.services import accounts


def _movements(dates: list[ColumnElement[bool]]) -> Select[tuple[UUID, int]]:
    query = select(col(models.Line.account_id), col(models.Line.units)).execution_options(yield_per=1000)
    if dates:
        query = query.join(models.Entry).where(*dates)
    return query


def balance(session: Session, account_id: UUID, dates: list[ColumnElement[bool]]) -> Decimal:
    """Sum signed movements using Python integers to avoid database overflow.

    Returns:
        Net movement in base currency.

    """
    accounts.require_accounts(session, {account_id})
    query = _movements(dates).where(col(models.Line.account_id) == account_id).with_only_columns(col(models.Line.units))
    return money.amount(sum(session.scalars(query)))


def trial_balance(session: Session, chart: tuple[schemas.Account, ...], dates: list[ColumnElement[bool]]) -> tuple[schemas.Balance, ...]:
    """Aggregate gross movements without dropping unused accounts.

    Returns:
        Debits, credits and net movement in chart order.

    """
    if not chart:
        return ()
    result = session.execute(_movements(dates))
    movements: dict[UUID, tuple[int, int]] = {}
    for account_id, units in result:
        debit, credit = movements.get(account_id, (0, 0))
        movements[account_id] = (debit + units, credit) if units > 0 else (debit, credit - units)
    balances = []
    for account in chart:
        debit_units, credit_units = movements.get(account.id, (0, 0))
        balances.append(
            schemas.Balance(
                account=account,
                debit=money.amount(debit_units),
                credit=money.amount(credit_units),
                net=money.amount(debit_units - credit_units),
            ),
        )
    return tuple(balances)
