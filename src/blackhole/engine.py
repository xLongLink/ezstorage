from uuid import UUID, uuid4
from datetime import UTC, date, datetime
from blackhole import money, models, schemas, reporting, exceptions
from itertools import groupby
from contextlib import asynccontextmanager
from sqlalchemy import select, update
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession


class Accounting:
    """Operate on one authorized ledger inside a caller-owned transaction."""

    def __init__(self, session: AsyncSession, ledger_id: UUID, *, actor: str, grants: frozenset[UUID]) -> None:
        """Bind trusted access state to a caller-owned session."""
        if not actor.strip() or len(actor) > 255:
            raise ValueError("Actor must contain 1–255 characters")
        self._session = session
        self._ledger_id = ledger_id
        self._actor = actor
        self._grants = frozenset(grants)

    @property
    def ledger_id(self) -> UUID:
        """The accounting scope selected for this service."""
        return self._ledger_id

    def _check(self) -> None:
        if self.ledger_id not in self._grants:
            raise exceptions.AccessError("Ledger access was not granted")
        if not self._session.in_transaction():
            raise exceptions.AccountingError("Begin a host transaction before using accounting")

    @asynccontextmanager
    async def _operation(self) -> AsyncGenerator[None]:
        self._check()
        if self._session.get_bind().dialect.name == "sqlite":
            connection = await self._session.connection()
            raw = await connection.get_raw_connection()
            driver = raw.driver_connection
            if driver is None:
                raise exceptions.AccountingError("Database connection is closed")
            # Legacy sqlite3 mode does not BEGIN for SELECT or SAVEPOINT.
            if not driver.in_transaction:
                await connection.exec_driver_sql("BEGIN")
        async with self._session.begin_nested():
            yield

    @asynccontextmanager
    async def _write(self) -> AsyncGenerator[None]:
        async with self._operation():
            if self._session.get_bind().dialect.name == "sqlite":
                # SQLite ignores FOR UPDATE; an update acquires its database-wide writer lock.
                await self._session.execute(update(models.Ledger).where(models.Ledger.id == self.ledger_id).values(id=models.Ledger.id))
            await self._ledger()
            yield

    async def _ledger(self) -> None:
        self._check()
        result = await self._session.scalars(select(models.Ledger.id).where(models.Ledger.id == self.ledger_id).with_for_update())
        ledger = result.one_or_none()
        if ledger is None:
            raise exceptions.AccountingError("Ledger not found")

    async def _accounts(self, account_id: UUID | None = None) -> tuple[schemas.Account, ...]:
        query = select(models.Account).where(models.Account.ledger_id == self.ledger_id).order_by(models.Account.code)
        if account_id is not None:
            query = query.where(models.Account.id == account_id)
        result = await self._session.scalars(query.execution_options(populate_existing=True))
        accounts = tuple(schemas.Account.model_validate(account) for account in result)
        if account_id is not None and not accounts:
            raise exceptions.AccountingError("Report account not found")
        return accounts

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
            if filters.account_id is not None:
                query = query.where(
                    select(models.Line.entry_id)
                    .where(
                        models.Line.entry_id == models.Entry.id,
                        models.Line.ledger_id == self.ledger_id,
                        models.Line.account_id == filters.account_id,
                    )
                    .correlate(models.Entry)
                    .exists()
                )
        result = await self._session.execute(query)
        entries = []
        for _, rows in groupby(result, key=lambda row: row[0].id):
            lines = tuple(rows)
            entry = lines[0][0]
            entries.append(
                schemas.Entry(
                    id=entry.id,
                    ledger_id=entry.ledger_id,
                    date=entry.date,
                    key=entry.key,
                    description=entry.description,
                    recorded_at=entry.recorded_at,
                    actor=entry.actor,
                    reverses_id=entry.reverses_id,
                    postings=tuple(schemas.Posting(account_id=line.account_id, amount=money.amount(line.units)) for _, line in lines),
                )
            )
        return tuple(entries)

    async def _entry(self, entry_id: UUID) -> schemas.Entry:
        entries = await self._entries(entry_id)
        if not entries:
            raise exceptions.AccountingError("Journal entry not found")
        return entries[0]

    async def create_ledger(self, config: schemas.LedgerConfig) -> None:
        """Create the ledger identified by this service's trusted grant."""
        async with self._operation():
            self._session.add(models.Ledger(id=self.ledger_id, **config.model_dump()))

    async def create_account(self, config: schemas.AccountConfig) -> schemas.Account:
        """Add an account with a fixed code."""
        async with self._write():
            account = models.Account(ledger_id=self.ledger_id, **config.model_dump())
            self._session.add(account)
            return schemas.Account.model_validate(account)

    async def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced entry, or return an identical idempotent submission."""
        async with self._write():
            return await self._post(journal)

    async def _post(self, request: schemas.Journal, reverses_id: UUID | None = None) -> schemas.Entry:
        amounts = tuple(money.units(posting.amount) for posting in request.postings)
        if len(amounts) < 2 or any(value == 0 for value in amounts) or sum(amounts) != 0:
            raise exceptions.AccountingError("At least two nonzero postings must sum exactly to zero")
        result = await self._session.execute(
            select(models.Entry.id, models.Entry.actor).where(models.Entry.ledger_id == self.ledger_id, models.Entry.key == request.key)
        )
        existing_header = result.one_or_none()
        if existing_header is not None:
            existing = await self._entry(existing_header.id)
            if (
                existing.date != request.date
                or existing.description != request.description
                or existing.postings != request.postings
                or existing_header.actor != self._actor
                or existing.reverses_id != reverses_id
            ):
                raise exceptions.IdempotencyError("Idempotency key was used with a different payload or actor")
            return existing
        requested = {posting.account_id for posting in request.postings}
        account_ids = await self._session.scalars(
            select(models.Account.id).where(models.Account.ledger_id == self.ledger_id, models.Account.id.in_(requested))
        )
        if set(account_ids) != requested:
            raise exceptions.AccountingError("Posting account must belong to this ledger")
        if reverses_id is not None:
            reversal_exists = await self._session.scalar(
                select(
                    select(models.Entry.id)
                    .where(models.Entry.ledger_id == self.ledger_id, models.Entry.reverses_id == reverses_id)
                    .exists()
                )
            )
            if reversal_exists:
                raise exceptions.AccountingError("Entry already has a direct reversal")
        header = dict(
            **request.model_dump(exclude={"postings"}),
            id=uuid4(),
            ledger_id=self.ledger_id,
            recorded_at=datetime.now(UTC),
            actor=self._actor,
            reverses_id=reverses_id,
        )
        self._session.add(models.Entry(**header))
        # No ORM relationships are needed; flush the header before its foreign-key lines.
        await self._session.flush()
        postings = []
        for position, (posting, value) in enumerate(zip(request.postings, amounts, strict=True)):
            postings.append(schemas.Posting(account_id=posting.account_id, amount=money.amount(value)))
            self._session.add(
                models.Line(ledger_id=self.ledger_id, entry_id=header["id"], position=position, account_id=posting.account_id, units=value)
            )
        return schemas.Entry.model_validate(header | {"postings": tuple(postings)})

    async def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Append an exact linked reversal without changing the original entry."""
        async with self._write():
            original = await self._entry(entry_id)
            request = schemas.Journal(
                date=date,
                key=key,
                description=description,
                postings=tuple(posting.model_copy(update={"amount": posting.amount.copy_negate()}) for posting in original.postings),
            )
            return await self._post(request, reverses_id=entry_id)

    async def journal(self, filters: schemas.ReportFilter) -> tuple[schemas.Entry, ...]:
        """Return whole entries with at least one matching line, never partial journals."""
        await self._ledger()
        if filters.account_id is not None:
            await self._accounts(filters.account_id)
        return await self._entries(filters=filters)

    async def trial_balance(self, filters: schemas.ReportFilter) -> schemas.TrialBalance:
        """Return direct account movements and balanced ledger totals."""
        await self._ledger()
        accounts = await self._accounts(filters.account_id)
        query = (
            select(models.Line.account_id, models.Line.units)
            .join(models.Entry, models.Entry.id == models.Line.entry_id)
            .where(models.Entry.ledger_id == self.ledger_id, models.Line.ledger_id == self.ledger_id, models.Entry.date <= filters.end)
        )
        if filters.start is not None:
            query = query.where(models.Entry.date >= filters.start)
        if filters.account_id is not None:
            query = query.where(models.Line.account_id == filters.account_id)
        result = await self._session.execute(query)
        return reporting.trial_balance(accounts, result.tuples())
