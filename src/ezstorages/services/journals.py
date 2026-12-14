from uuid import UUID, uuid4
from datetime import UTC, date, datetime
from sqlmodel import col
from ezstorages import money, models, schemas
from sqlalchemy import Select, ColumnElement, exists, insert, select
from sqlalchemy.orm import Session
from ezstorages.services import periods, accounts

_CENT = money.amount(1)


def amounts(journal: schemas.Journal) -> tuple[int, ...]:
    """Validate the journal before acquiring a write lock.

    Returns:
        Signed minor units in posting order.

    Raises:
        ValueError: The journal is empty, contains a zero amount or does not balance.

    """
    amounts = tuple(money.units(posting.amount) for posting in journal.postings)
    if not amounts or 0 in amounts or sum(amounts) != 0:
        msg = "At least two nonzero postings must sum exactly to zero"
        raise ValueError(msg)
    return amounts


def _posting(line: models.Line) -> schemas.Posting:
    return schemas.Posting(
        account_id=line.account_id,
        amount=money.amount(line.units),
        currency=line.currency,
        foreign_amount=money.amount(line.foreign_units) if line.foreign_units is not None else None,
    )


def _entry_query() -> Select[tuple[models.Entry]]:
    return select(models.Entry).execution_options(populate_existing=True)


def _entry(entry: models.Entry, source_id: UUID) -> schemas.Entry:
    return schemas.Entry(
        id=entry.id,
        source_id=source_id,
        date=entry.date,
        key=entry.key,
        description=entry.description,
        recorded_at=entry.recorded_at,
        actor=entry.actor,
        reversal_of=entry.reversal_of,
        postings=tuple(_posting(line) for line in entry.lines),
    )


def _find_entry(session: Session, condition: ColumnElement[bool], source_id: UUID) -> schemas.Entry | None:
    record = session.scalars(_entry_query().where(condition)).unique().one_or_none()
    return _entry(record, source_id) if record is not None else None


def read(session: Session, source_id: UUID, dates: list[ColumnElement[bool]]) -> tuple[schemas.Entry, ...]:
    """Load complete entries with ordered lines.

    Returns:
        Entries in chronological order with their ledger provenance.

    """
    query = _entry_query().where(*dates).order_by(col(models.Entry.date), col(models.Entry.recorded_at), col(models.Entry.id))
    return tuple(_entry(record, source_id) for record in session.scalars(query).unique())


def transfer(  # ruff: ignore[too-many-arguments]
    *,
    debit: schemas.Account,
    credit: schemas.Account,
    amount: money.DecimalInput,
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
    value = money.decimal(amount)
    if value <= 0 or debit.id == credit.id:
        msg = "Transfer requires a positive amount and distinct accounts"
        raise ValueError(msg)
    return schemas.Journal(
        date=date,
        key=key,
        description=description,
        postings=(
            schemas.Posting(account_id=debit.id, amount=value),
            schemas.Posting(account_id=credit.id, amount=value.copy_negate()),
        ),
    )


def reversal(  # ruff: ignore[too-many-arguments]
    session: Session,
    source_id: UUID,
    entry_id: UUID,
    *,
    date: date,
    key: str,
    description: str,
) -> schemas.Journal:
    """Build an offsetting journal without editing posted history.

    Returns:
        The original postings with both base and source amounts negated.

    Raises:
        ValueError: The original is missing or dated after the reversal.

    """
    original = _find_entry(session, col(models.Entry.id) == entry_id, source_id)
    if original is None:
        msg = "Journal entry not found"
        raise ValueError(msg)
    if date < original.date:
        msg = "Reversal cannot precede its original"
        raise ValueError(msg)
    postings = tuple(
        line.model_copy(
            update={
                "amount": line.amount.copy_negate(),
                "foreign_amount": line.foreign_amount.copy_negate() if line.foreign_amount is not None else None,
            },
        )
        for line in original.postings
    )
    return schemas.Journal(date=date, key=key, description=description, postings=postings)


def _verify_retry(actor: str, existing: schemas.Entry, journal: schemas.Journal, reversal_of: UUID | None) -> None:
    if (
        existing.date != journal.date
        or existing.description != journal.description
        or existing.postings != journal.postings
        or existing.actor != actor
        or existing.reversal_of != reversal_of
    ):
        msg = "Idempotency key was used with a different payload or actor"
        raise ValueError(msg)


def post(  # ruff: ignore[too-many-arguments]
    session: Session,
    settings: models.Settings,
    actor: str,
    journal: schemas.Journal,
    units_by_line: tuple[int, ...],
    *,
    reversal_of: UUID | None = None,
) -> schemas.Entry:
    """Post under the ledger lock, checking retries before closed periods.

    Returns:
        The original entry for an identical retry, otherwise the new entry.

    Raises:
        ValueError: The entry is already reversed or the source currency is invalid.

    """
    existing = _find_entry(session, col(models.Entry.key) == journal.key, settings.source_id)
    if existing is not None:
        _verify_retry(actor, existing, journal, reversal_of)
        return existing
    periods.require_open(session, journal.date)
    if reversal_of is not None and session.scalar(select(exists().where(col(models.Entry.reversal_of) == reversal_of))):
        msg = "Entry already reversed"
        raise ValueError(msg)
    postings = []
    account_ids = set()
    for line, units in zip(journal.postings, units_by_line, strict=True):
        if line.currency and (not settings.currency or settings.currency == line.currency):
            msg = "Foreign postings require a distinct ledger currency"
            raise ValueError(msg)
        account_ids.add(line.account_id)
        postings.append(line if line.amount.same_quantum(_CENT) else line.model_copy(update={"amount": money.amount(units)}))
    accounts.require_accounts(session, account_ids)
    entry = schemas.Entry(
        date=journal.date,
        key=journal.key,
        description=journal.description,
        reversal_of=reversal_of,
        id=uuid4(),
        source_id=settings.source_id,
        recorded_at=datetime.now(UTC),
        actor=actor,
        postings=tuple(postings),
    )
    _insert(session, entry, units_by_line)
    return entry


def _insert(session: Session, entry: schemas.Entry, units_by_line: tuple[int, ...]) -> None:
    header = entry.model_dump(exclude={"postings", "source_id"})
    session.execute(insert(models.Entry).values(**header))
    lines = [
        {
            "entry_id": entry.id,
            "position": position,
            "account_id": posting.account_id,
            "units": value,
            "currency": posting.currency,
            "foreign_units": money.units(posting.foreign_amount) if posting.foreign_amount is not None else None,
        }
        for position, (posting, value) in enumerate(zip(entry.postings, units_by_line, strict=True))
    ]
    session.execute(insert(models.Line).execution_options(render_nulls=True), lines)
