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
    """Require active posting accounts belonging to this ledger."""
    requested = {posting.account_id for posting in request.postings}
    result = await ledger.session.execute(
        select(models.Account.id, models.Account.active).where(
            models.Account.ledger_id == ledger.ledger_id, models.Account.id.in_(requested)
        )
    )
    accounts = {account.id: account.active for account in result}
    if accounts.keys() != requested:
        raise exceptions.AccountingError("Posting account must belong to this ledger")
    if not all(accounts.values()):
        raise exceptions.AccountingError("Posting account must be active")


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
        # A retry remains valid even if its accounts have since been disabled.
        return await ledger.entry(existing.id, scale)
    await validate_accounts(ledger, request)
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
        **request.model_dump(exclude={"postings"}),
        id=uuid4(),
        ledger_id=ledger.ledger_id,
        recorded_at=datetime.now(UTC),
        actor=ledger.actor,
        reverses_id=reverses_id,
    )
    ledger.session.add(models.Entry(**header, fingerprint=digest))
    # No ORM relationships are needed; flush the header before its foreign-key lines.
    await ledger.session.flush()
    postings = []
    for position, (posting, value) in enumerate(zip(request.postings, amounts, strict=True)):
        postings.append(schemas.Posting(account_id=posting.account_id, amount=money.amount(value, scale), reference=posting.reference))
        ledger.session.add(
            models.Line(
                ledger_id=ledger.ledger_id,
                entry_id=header["id"],
                position=position,
                account_id=posting.account_id,
                units=value,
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
