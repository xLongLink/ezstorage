from uuid import UUID
from blackhole import money, models, schemas, exceptions
from itertools import groupby
from contextlib import asynccontextmanager
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession


class LedgerSession:
    """Keep authorization, locking, and persistence within the host transaction."""

    def __init__(self, session: AsyncSession, ledger_id: UUID, *, actor: str, grants: frozenset[UUID]) -> None:
        """Bind trusted access state to a caller-owned session."""
        if not actor.strip() or len(actor) > 255:
            raise ValueError("Actor must contain 1–255 characters")
        self.session = session
        self.ledger_id = ledger_id
        self.actor = actor
        self.grants = frozenset(grants)

    def check(self) -> None:
        """Require ledger authorization and an active host transaction."""
        if self.ledger_id not in self.grants:
            raise exceptions.AccessDenied("Ledger access was not granted")
        if not self.session.in_transaction():
            raise exceptions.AccountingError("Begin a host transaction before using accounting")

    @asynccontextmanager
    async def operation(self) -> AsyncGenerator[None]:
        """Isolate accounting failures without finishing the host transaction."""
        self.check()
        if self.session.get_bind().dialect.name == "sqlite":
            connection = await self.session.connection()
            raw = await connection.get_raw_connection()
            driver = raw.driver_connection
            if driver is None:
                raise exceptions.AccountingError("Database connection is closed")
            # Legacy sqlite3 mode does not BEGIN for SELECT or SAVEPOINT.
            if not driver.in_transaction:
                await connection.exec_driver_sql("BEGIN")
        try:
            # Roll back this operation only; the host still owns the outer transaction.
            async with self.session.begin_nested():
                yield
        except IntegrityError as error:
            raise exceptions.InvalidEntry("Accounting database constraint rejected the operation") from error

    @asynccontextmanager
    async def write(self) -> AsyncGenerator[models.Ledger]:
        """Serialize a write and isolate it with an operation-local savepoint."""
        async with self.operation():
            if self.session.get_bind().dialect.name == "sqlite":
                # SQLite ignores FOR UPDATE; an update acquires its database-wide writer lock.
                await self.session.execute(update(models.Ledger).where(models.Ledger.id == self.ledger_id).values(id=models.Ledger.id))
            yield await self.ledger()

    async def ledger(self) -> models.Ledger:
        """Load and lock the authorized ledger for the host transaction."""
        self.check()
        result = await self.session.scalars(
            select(models.Ledger).where(models.Ledger.id == self.ledger_id).with_for_update().execution_options(populate_existing=True)
        )
        ledger = result.one_or_none()
        if ledger is None:
            raise exceptions.NotFound("Ledger not found")
        return ledger

    async def accounts(self) -> tuple[schemas.Account, ...]:
        """Load current account definitions in code order."""
        result = await self.session.scalars(
            select(models.Account)
            .where(models.Account.ledger_id == self.ledger_id)
            .order_by(models.Account.code)
            .execution_options(populate_existing=True)
        )
        return tuple(schemas.Account.model_validate(account) for account in result)

    async def periods(self) -> tuple[schemas.Period, ...]:
        """Load periods and closing provenance in accounting-date order."""
        result = await self.session.scalars(
            select(models.Period)
            .where(models.Period.ledger_id == self.ledger_id)
            .order_by(models.Period.start)
            .execution_options(populate_existing=True)
        )
        return tuple(schemas.Period.model_validate(period) for period in result)

    async def entries(self, scale: int, entry_id: UUID | None = None) -> tuple[schemas.Entry, ...]:
        """Reconstruct ordered journal entries from headers and posting lines."""
        query = (
            select(models.Entry, models.Line)
            .join(models.Line, models.Line.entry_id == models.Entry.id)
            .where(models.Entry.ledger_id == self.ledger_id)
            .order_by(models.Entry.date, models.Entry.recorded_at, models.Entry.id, models.Line.position)
            .execution_options(populate_existing=True)
        )
        if entry_id is not None:
            query = query.where(models.Entry.id == entry_id)
        result = await self.session.execute(query)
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
                    reference=entry.reference,
                    corrects_id=entry.corrects_id,
                    reverses_id=entry.reverses_id,
                    postings=tuple(
                        schemas.Posting(
                            account_id=line.account_id,
                            amount=money.amount(line.units, scale),
                            dimensions=tuple(schemas.Dimension(key=key, value=value) for key, value in line.dimensions.items()),
                            reference=line.reference,
                        )
                        for _, line in lines
                    ),
                )
            )
        return tuple(entries)

    async def entry(self, entry_id: UUID, scale: int) -> schemas.Entry:
        """Load one journal entry within the selected ledger."""
        entries = await self.entries(scale, entry_id)
        if not entries:
            raise exceptions.NotFound("Journal entry not found")
        return entries[0]
