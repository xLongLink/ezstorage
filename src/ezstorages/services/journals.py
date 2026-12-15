from uuid import UUID
from datetime import UTC, date, datetime
from sqlmodel import col
from ezstorages import models, schemas
from sqlalchemy import ColumnElement, exists, select
from sqlalchemy.orm import Session
from ezstorages.services import periods
from ezstorages.services.records import detach


def find(session: Session, entry_id: UUID) -> models.Entry | None:
    """Look up a journal entry by its event UUID.

    Returns:
        The detached entry, or None if the event has not been posted.

    """
    record = session.get(models.Entry, entry_id, populate_existing=True)
    return detach(session, record) if record is not None else None


def read(session: Session, dates: list[ColumnElement[bool]]) -> tuple[models.Entry, ...]:
    """Load complete entries with ordered postings.

    Returns:
        Entries in chronological order.

    """
    query = (
        select(models.Entry)
        .where(*dates)
        .execution_options(populate_existing=True)
        .order_by(col(models.Entry.date), col(models.Entry.recorded_at), col(models.Entry.id))
    )
    return tuple(detach(session, record) for record in session.scalars(query).unique())


def reversal(
    session: Session,
    entry_id: UUID,
    *,
    date: date,
    reversal_id: UUID,
    description: str,
) -> models.Entry:
    """Post an offsetting journal without editing posted history.

    Returns:
        The linked entry with all original amounts negated.

    Raises:
        ValueError: The original is missing, the reversal predates it or posting is rejected.

    """
    original = find(session, entry_id)
    if original is None:
        msg = "Journal entry not found"
        raise ValueError(msg)
    if date < original.date:
        msg = "Reversal cannot precede its original"
        raise ValueError(msg)
    postings = tuple(schemas.Posting(account=item.account, amount=-item.amount) for item in original.postings)
    journal = schemas.Journal(date=date, id=reversal_id, description=description, postings=postings)
    return post(session, journal, reversal_of=entry_id)


def post(
    session: Session,
    journal: schemas.Journal,
    *,
    reversal_of: UUID | None = None,
) -> models.Entry:
    """Post under the ledger lock, checking retries before closed periods.

    Returns:
        The original entry for an identical retry, otherwise the new entry.

    Raises:
        ValueError: The retry differs from the original, the period is closed or the entry is already reversed.

    """
    existing = find(session, journal.id)
    if existing is not None:
        if existing.reversal_of != reversal_of or schemas.Journal.model_validate(existing, from_attributes=True) != journal:
            msg = "Entry ID was used with a different payload"
            raise ValueError(msg)
        return existing
    periods.require_open(session, journal.date)
    if reversal_of is not None and session.scalar(select(exists().where(col(models.Entry.reversal_of) == reversal_of))):
        msg = "Entry already reversed"
        raise ValueError(msg)
    entry = models.Entry(
        id=journal.id,
        date=journal.date,
        description=journal.description,
        reversal_of=reversal_of,
        recorded_at=datetime.now(UTC),
        postings=[
            models.Posting(position=position, account=posting.account, amount=posting.amount)  # ty: ignore[missing-argument]  # Flush sets entry_id.
            for position, posting in enumerate(journal.postings)
        ],
    )
    session.add(entry)
    session.flush()
    return detach(session, entry)
