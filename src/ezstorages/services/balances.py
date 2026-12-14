from uuid import UUID
from decimal import Decimal
from sqlmodel import col
from ezstorages import money, models, schemas
from sqlalchemy import Select, ColumnElement, select
from sqlalchemy.orm import Session


def _movements(dates: list[ColumnElement[bool]]) -> Select[tuple[str, int]]:
    query = select(col(models.Line.account), col(models.Line.units)).execution_options(yield_per=1000)
    if dates:
        query = query.join(models.Entry).where(*dates)
    return query


def balance(session: Session, account: str, dates: list[ColumnElement[bool]]) -> Decimal:
    """Sum signed movements using Python integers to avoid database overflow.

    Returns:
        Net movement in base currency.

    """
    query = _movements(dates).where(col(models.Line.account) == account).with_only_columns(col(models.Line.units))
    return money.amount(sum(session.scalars(query)))


def trial_balance(session: Session, source_id: UUID, dates: list[ColumnElement[bool]]) -> tuple[schemas.Balance, ...]:
    """Aggregate gross movements for codes with postings in the selected period.

    Returns:
        Debits, credits and net movement in account code order.

    """
    movements: dict[str, tuple[int, int]] = {}
    for account, units in session.execute(_movements(dates)):
        debit, credit = movements.get(account, (0, 0))
        movements[account] = (debit + units, credit) if units > 0 else (debit, credit - units)
    balances = []
    for account, (debit_units, credit_units) in sorted(movements.items()):
        balances.append(
            schemas.Balance(
                source_id=source_id,
                account=account,
                debit=money.amount(debit_units),
                credit=money.amount(credit_units),
                net=money.amount(debit_units - credit_units),
            ),
        )
    return tuple(balances)
