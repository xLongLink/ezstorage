from uuid import UUID, uuid4
from datetime import UTC, datetime
from ezstorage import money, models, schemas, exceptions
from itertools import chain, groupby
from contextlib import asynccontextmanager
from sqlalchemy import func, select
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession


class Accounting:
    """Operate on one host-authorized ledger inside a caller-owned transaction."""

    def __init__(self, session: AsyncSession, ledger_id: UUID, *, actor: str) -> None:
        """Bind a host-authorized ledger and actor to a caller-owned session."""
        if not actor.strip() or len(actor) > 255:
            raise ValueError("Actor must contain 1–255 characters")
        self._session = session
        self._ledger_id = ledger_id
        self._actor = actor

    @property
    def ledger_id(self) -> UUID:
        """The accounting scope selected for this service."""
        return self._ledger_id

    def _check(self) -> None:
        if not self._session.in_transaction():
            raise exceptions.AccountingError("Begin a host transaction before using accounting")

    @asynccontextmanager
    async def _operation(self) -> AsyncGenerator[None]:
        self._check()
        async with self._session.begin_nested():
            yield

    async def _ledger(self) -> None:
        self._check()
        ledger = await self._session.scalar(select(models.Ledger.id).where(models.Ledger.id == self.ledger_id).with_for_update())
        if ledger is None:
            raise exceptions.AccountingError("Ledger not found")

    async def _entries(self, entry_id: UUID | None = None, filters: schemas.ReportFilter | None = None) -> tuple[schemas.Entry, ...]:
        query = (
            select(models.Entry, models.Line)
            .join(models.Line, models.Line.entry_id == models.Entry.id)
            .where(models.Entry.ledger_id == self.ledger_id)
            .order_by(models.Entry.date, models.Entry.recorded_at, models.Entry.id, models.Line.position)
            .execution_options(populate_existing=True)
        )
        if entry_id is not None:
            query = query.where(models.Entry.id == entry_id)
        if filters is not None:
            query = query.where(models.Entry.date <= filters.end)
            if filters.start is not None:
                query = query.where(models.Entry.date >= filters.start)
        result = await self._session.execute(query)
        entries = []
        for _, rows in groupby(result, key=lambda row: row[0].id):
            first = next(rows)
            entry = first[0]
            entries.append(
                schemas.Entry(
                    id=entry.id,
                    ledger_id=entry.ledger_id,
                    date=entry.date,
                    key=entry.key,
                    description=entry.description,
                    recorded_at=entry.recorded_at,
                    actor=entry.actor,
                    postings=tuple(
                        schemas.Posting(account_id=line.account_id, amount=money.amount(line.units)) for _, line in chain((first,), rows)
                    ),
                )
            )
        return tuple(entries)

    async def create_ledger(self) -> None:
        """Create the ledger selected by the host."""
        async with self._operation():
            self._session.add(models.Ledger(id=self.ledger_id))

    async def create_account(self, config: schemas.AccountConfig) -> schemas.Account:
        """Add an account with a fixed code."""
        async with self._operation():
            await self._ledger()
            account = models.Account(ledger_id=self.ledger_id, **config.model_dump())
            self._session.add(account)
            return schemas.Account.model_validate(account)

    async def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced entry, or return an identical idempotent submission."""
        async with self._operation():
            await self._ledger()
            amounts = tuple(money.units(posting.amount) for posting in journal.postings)
            if len(amounts) < 2 or any(value == 0 for value in amounts) or sum(amounts) != 0:
                raise exceptions.AccountingError("At least two nonzero postings must sum exactly to zero")
            existing_id = await self._session.scalar(
                select(models.Entry.id).where(models.Entry.ledger_id == self.ledger_id, models.Entry.key == journal.key)
            )
            if existing_id is not None:
                entries = await self._entries(existing_id)
                if not entries:
                    raise exceptions.AccountingError("Journal entry not found")
                existing = entries[0]
                if (
                    existing.date != journal.date
                    or existing.description != journal.description
                    or existing.postings != journal.postings
                    or existing.actor != self._actor
                ):
                    raise exceptions.IdempotencyError("Idempotency key was used with a different payload or actor")
                return existing
            requested = {posting.account_id for posting in journal.postings}
            account_ids = await self._session.scalars(
                select(models.Account.id).where(models.Account.ledger_id == self.ledger_id, models.Account.id.in_(requested))
            )
            if set(account_ids) != requested:
                raise exceptions.AccountingError("Posting account must belong to this ledger")
            entry = schemas.Entry(
                date=journal.date,
                description=journal.description,
                key=journal.key,
                id=uuid4(),
                ledger_id=self.ledger_id,
                recorded_at=datetime.now(UTC),
                actor=self._actor,
                postings=tuple(
                    schemas.Posting(account_id=posting.account_id, amount=money.amount(value))
                    for posting, value in zip(journal.postings, amounts, strict=True)
                ),
            )
            self._session.add(models.Entry(**entry.model_dump(exclude={"postings"})))
            # No ORM relationships are needed; flush the header before its foreign-key lines.
            await self._session.flush()
            for position, (posting, value) in enumerate(zip(journal.postings, amounts, strict=True)):
                self._session.add(
                    models.Line(ledger_id=self.ledger_id, entry_id=entry.id, position=position, account_id=posting.account_id, units=value)
                )
            return entry

    async def journal(self, filters: schemas.ReportFilter) -> tuple[schemas.Entry, ...]:
        """Return whole ledger entries within the inclusive date range."""
        await self._ledger()
        return await self._entries(filters=filters)

    async def trial_balance(self, filters: schemas.ReportFilter) -> tuple[schemas.Balance, ...]:
        """Return ledger account movements aggregated in exact minor units."""
        await self._ledger()
        query = (
            select(
                models.Line.account_id,
                func.sum(models.Line.units).filter(models.Line.units > 0).label("debit"),
                func.sum(-models.Line.units).filter(models.Line.units < 0).label("credit"),
            )
            .join(models.Entry, models.Entry.id == models.Line.entry_id)
            .where(models.Entry.ledger_id == self.ledger_id, models.Line.ledger_id == self.ledger_id, models.Entry.date <= filters.end)
        )
        if filters.start is not None:
            query = query.where(models.Entry.date >= filters.start)
        movements = query.group_by(models.Line.account_id).subquery()
        query = (
            select(models.Account, movements.c.debit, movements.c.credit)
            .outerjoin(movements, movements.c.account_id == models.Account.id)
            .where(models.Account.ledger_id == self.ledger_id)
            .order_by(models.Account.code)
            .execution_options(populate_existing=True)
        )
        result = await self._session.execute(query)
        balances = []
        for account, debit, credit in result:
            debit_units, credit_units = int(debit or 0), int(credit or 0)
            balances.append(
                schemas.Balance(
                    account=schemas.Account.model_validate(account),
                    debit=money.amount(debit_units),
                    credit=money.amount(credit_units),
                    net=money.amount(debit_units - credit_units),
                )
            )
        return tuple(balances)
