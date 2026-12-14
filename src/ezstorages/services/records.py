from datetime import UTC
from ezstorages import models
from sqlalchemy.orm import Session


def detach[T: (models.Entry, models.ClosedPeriod)](session: Session, record: T) -> T:
    """Detach a result and restore UTC on SQLite timestamps.

    Returns:
        A record that remains readable after the host transaction ends.

    """
    session.expunge(record)
    if record.recorded_at.tzinfo is None:
        record.recorded_at = record.recorded_at.replace(tzinfo=UTC)
    return record
