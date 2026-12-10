import json
import hashlib
from uuid import UUID, uuid4
from datetime import UTC, date, datetime
from blackhole import money, models, schemas, database, exceptions
from sqlalchemy import select


def fingerprint(request: schemas.Journal, amounts: tuple[int, ...], actor: str, reverses_id: UUID | None) -> str:
    """Bind idempotency to exact units, provenance, and posting intent."""
    payload = request.model_dump(mode="json")
    # Equivalent decimal spellings must produce the same idempotency identity.
    for posting, value in zip(payload["postings"], amounts, strict=True):
        posting["amount"] = value
    payload["actor"] = actor
    payload["reverses_id"] = str(reverses_id) if reverses_id else None
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


async def validate_accounts(ledger: database.LedgerSession, request: schemas.Journal) -> None:
    """Require same-ledger postable accounts with active ancestors."""
    result = await ledger.session.execute(
        select(models.Account.id, models.Account.parent_id, models.Account.active, models.Account.postable).where(
            models.Account.ledger_id == ledger.ledger_id
        )
    )
    accounts = {account.id: account for account in result}
    validated: set[UUID] = set()
    for posting in request.postings:
        if posting.account_id in validated:
            continue
        account = accounts.get(posting.account_id)
        if account is None:
            raise exceptions.AccountingError("Posting account must belong to this ledger")
        if not account.active or not account.postable:
            raise exceptions.AccountingError("Posting account must be active and postable")
        parent_id = account.parent_id
        while parent_id is not None:
            parent = accounts[parent_id]
            if not parent.active:
                raise exceptions.AccountingError("Posting account has an inactive ancestor")
            parent_id = parent.parent_id
        validated.add(account.id)


async def posting_period(ledger: database.LedgerSession, accounting_date: date) -> UUID:
    """Require an open period covering the requested accounting date."""
    result = await ledger.session.execute(
        select(models.Period.id, models.Period.closed_at).where(
            models.Period.ledger_id == ledger.ledger_id, models.Period.start <= accounting_date, models.Period.end >= accounting_date
        )
    )
    period = result.one_or_none()
    if period is None:
        raise exceptions.AccountingError("Accounting date is not covered by a period")
    if period.closed_at is not None:
        raise exceptions.AccountingError("Accounting period is closed")
    return period.id


async def post(ledger: database.LedgerSession, scale: int, request: schemas.Journal, reverses_id: UUID | None = None) -> schemas.Entry:
    """Validate and append a journal while retaining identical retries."""
    amounts = tuple(money.units(posting.amount, scale) for posting in request.postings)
    if len(amounts) < 2 or any(value == 0 for value in amounts) or sum(amounts) != 0:
        raise exceptions.AccountingError("At least two nonzero postings must sum exactly to zero")
    digest = fingerprint(request, amounts, ledger.actor, reverses_id)
    result = await ledger.session.execute(
        select(models.Entry.id, models.Entry.fingerprint).where(models.Entry.ledger_id == ledger.ledger_id, models.Entry.key == request.key)
    )
    existing = result.one_or_none()
    if existing is not None:
        if existing.fingerprint != digest:
            raise exceptions.IdempotencyError("Idempotency key was used with a different payload or actor")
        # A retry remains valid even if the period or accounts have since been closed.
        return await ledger.entry(existing.id, scale)
    await validate_accounts(ledger, request)
    period_id = await posting_period(ledger, request.date)
    if request.corrects_id is not None:
        corrects_exists = await ledger.session.scalar(
            select(
                select(models.Entry.id).where(models.Entry.ledger_id == ledger.ledger_id, models.Entry.id == request.corrects_id).exists()
            )
        )
        if not corrects_exists:
            raise exceptions.AccountingError("Journal entry not found")
    if reverses_id is not None:
        reversal_exists = await ledger.session.scalar(
            select(
                select(models.Entry.id).where(models.Entry.ledger_id == ledger.ledger_id, models.Entry.reverses_id == reverses_id).exists()
            )
        )
        if reversal_exists:
            raise exceptions.AccountingError("Entry already has a direct reversal")
    header = dict(
        **request.model_dump(exclude={"postings", "dimensions"}),
        id=uuid4(),
        ledger_id=ledger.ledger_id,
        recorded_at=datetime.now(UTC),
        actor=ledger.actor,
        reverses_id=reverses_id,
    )
    ledger.session.add(models.Entry(**header, period_id=period_id, fingerprint=digest))
    # No ORM relationships are needed; flush the header before its foreign-key lines.
    await ledger.session.flush()
    defaults = {dimension.key: dimension.value for dimension in request.dimensions}
    postings = []
    for position, (posting, value) in enumerate(zip(request.postings, amounts, strict=True)):
        dimensions = defaults | {dimension.key: dimension.value for dimension in posting.dimensions}
        postings.append(
            schemas.Posting(
                account_id=posting.account_id,
                amount=money.amount(value, scale),
                dimensions=tuple(schemas.Dimension(key=key, value=value) for key, value in dimensions.items()),
                reference=posting.reference,
            )
        )
        ledger.session.add(
            models.Line(
                ledger_id=ledger.ledger_id,
                entry_id=header["id"],
                position=position,
                account_id=posting.account_id,
                units=value,
                dimensions=dimensions,
                reference=posting.reference,
            )
        )
    return schemas.Entry.model_validate(header | {"postings": tuple(postings)})


async def reverse(ledger: database.LedgerSession, scale: int, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
    """Append an exact linked reversal without changing the original entry."""
    original = await ledger.entry(entry_id, scale)
    request = schemas.Journal(
        date=date,
        key=key,
        description=description,
        reference=original.reference,
        corrects_id=original.id,
        postings=tuple(posting.model_copy(update={"amount": posting.amount.copy_negate()}) for posting in original.postings),
    )
    return await post(ledger, scale, request, reverses_id=entry_id)
