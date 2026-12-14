from uuid import UUID, uuid4
from datetime import UTC, date, datetime
from sqlmodel import col
from ezstorages import models, schemas
from sqlalchemy import ColumnElement, exists, select
from sqlalchemy.orm import Session
from ezstorages.types import Money
from ezstorages.services import periods
from ezstorages.services.records import detach


def validate(journal: schemas.Journal) -> None:
    """Validate the journal before acquiring a write lock.

    Raises:
        ValueError: The journal is empty, contains a zero amount or does not balance.

    """
    amounts = tuple(posting.amount for posting in journal.postings)
    if not amounts or 0 in amounts or sum(amounts) != 0:
        msg = "At least two nonzero postings must sum exactly to zero"
        raise ValueError(msg)


def _find_entry(session: Session, condition: ColumnElement[bool]) -> models.Entry | None:
    query = select(models.Entry).where(condition).execution_options(populate_existing=True)
    record = session.scalars(query).unique().one_or_none()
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


def transfer(  # ruff: ignore[too-many-arguments]
    *,
    debit: str,
    credit: str,
    amount: Money,
    date: date,
    key: str,
    description: str,
) -> schemas.Journal:
    """Build the same journal used for a compound posting.

    Returns:
        A two-line request with the debit first.

    Raises:
        ValueError: The amount is not positive or the accounts coincide.

    """
    debit_line = schemas.Posting(account=debit, amount=amount)
    credit_line = schemas.Posting(account=credit, amount=-debit_line.amount)
    if debit_line.amount <= 0 or debit_line.account == credit_line.account:
        msg = "Transfer requires a positive amount and distinct accounts"
        raise ValueError(msg)
    return schemas.Journal(
        date=date,
        key=key,
        description=description,
        postings=(debit_line, credit_line),
    )


def reversal(
    session: Session,
    entry_id: UUID,
    *,
    date: date,
    key: str,
    description: str,
) -> schemas.Journal:
    """Build an offsetting journal without editing posted history.

    Returns:
        The original postings with all amounts negated.

    Raises:
        ValueError: The original is missing or dated after the reversal.

    """
    original = _find_entry(session, col(models.Entry.id) == entry_id)
    if original is None:
        msg = "Journal entry not found"
        raise ValueError(msg)
    if date < original.date:
        msg = "Reversal cannot precede its original"
        raise ValueError(msg)
    postings = tuple(schemas.Posting(account=item.account, amount=-item.units) for item in original.postings)
    return schemas.Journal(date=date, key=key, description=description, postings=postings)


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
    existing = _find_entry(session, col(models.Entry.key) == journal.key)
    if existing is not None:
        if existing.reversal_of != reversal_of or schemas.Journal.model_validate(existing, from_attributes=True) != journal:
            msg = "Idempotency key was used with a different payload"
            raise ValueError(msg)
        return existing
    periods.require_open(session, journal.date)
    if reversal_of is not None and session.scalar(select(exists().where(col(models.Entry.reversal_of) == reversal_of))):
        msg = "Entry already reversed"
        raise ValueError(msg)
    entry_id = uuid4()
    entry = models.Entry(
        id=entry_id,
        date=journal.date,
        key=journal.key,
        description=journal.description,
        reversal_of=reversal_of,
        recorded_at=datetime.now(UTC),
        postings=[
            models.Posting(entry_id=entry_id, position=position, account=posting.account, units=posting.amount)
            for position, posting in enumerate(journal.postings)
        ],
    )
    session.add(entry)
    session.flush()
    return detach(session, entry)
