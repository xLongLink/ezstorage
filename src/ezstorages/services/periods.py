from datetime import UTC, date, datetime
from sqlmodel import col
from ezstorages import models, schemas
from sqlalchemy import Select, select
from sqlalchemy.orm import Session


def _overlapping(start: date, end: date) -> Select[tuple[models.ClosedPeriod]]:
    period = models.ClosedPeriod
    return select(period).where(col(period.start) <= end, col(period.end) >= start)


def require_open(session: Session, day: date) -> None:
    """Check a new journal's posting date.

    Raises:
        ValueError: The date falls in a closed period.

    """
    if session.scalar(select(_overlapping(day, day).exists())):
        msg = "Cannot post to a closed period"
        raise ValueError(msg)


def close(session: Session, start: date, end: date, actor: str) -> schemas.ClosedPeriod:
    """Record an inclusive period lock.

    Returns:
        The original lock on an identical retry, otherwise the new lock.

    Raises:
        ValueError: Another lock overlaps the requested dates.

    """
    record = session.scalar(_overlapping(start, end).limit(1))
    if record is None:
        record = models.ClosedPeriod(start=start, end=end, actor=actor, recorded_at=datetime.now(UTC))
        session.add(record)
    elif (record.start, record.end) != (start, end):
        msg = "Period overlaps an existing close"
        raise ValueError(msg)
    return schemas.ClosedPeriod.model_validate(record)


def closed(session: Session) -> tuple[schemas.ClosedPeriod, ...]:
    """Read recorded period locks.

    Returns:
        Closed periods ordered by start date.

    """
    period = models.ClosedPeriod
    records = session.scalars(select(period).order_by(col(period.start)))
    return tuple(schemas.ClosedPeriod.model_validate(record) for record in records)
