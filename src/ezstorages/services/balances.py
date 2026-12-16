from sqlmodel import col
from ezstorages import models, schemas
from sqlalchemy import Select, ColumnElement, select
from sqlalchemy.orm import Session
from ezstorages.types import major_units


def _movements[T: tuple](query: Select[T], dates: list[ColumnElement[bool]]) -> Select[T]:
    if dates:
        query = query.join(models.Entry).where(*dates)
    return query.execution_options(yield_per=1000)


def balance(session: Session, account: str, dates: list[ColumnElement[bool]]) -> int:
    """Sum signed movements using Python integers to avoid database overflow.

    Returns:
        Net movement in minor units.

    """
    query = select(col(models.Posting.amount)).where(col(models.Posting.account) == account)
    return sum(session.scalars(_movements(query, dates)))


def report(session: Session, dates: list[ColumnElement[bool]]) -> tuple[schemas.Balance, ...]:
    """Aggregate gross movements for codes with postings in the selected period.

    Returns:
        Debits, credits and net movement in account code order.

    """
    movements: dict[str, tuple[int, int]] = {}
    query = select(col(models.Posting.account), col(models.Posting.amount))
    for account, units in session.execute(_movements(query, dates)):
        debit, credit = movements.get(account, (0, 0))
        movements[account] = (debit + units, credit) if units > 0 else (debit, credit - units)
    return tuple(
        schemas.Balance(account=account, debit=major_units(debit), credit=major_units(credit), net=major_units(debit - credit))
        for account, (debit, credit) in sorted(movements.items())
    )
