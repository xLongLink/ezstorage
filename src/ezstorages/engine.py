import operator
from uuid import UUID, uuid4
from typing import Unpack
from decimal import Decimal
from datetime import UTC, date, datetime
from pydantic import TypeAdapter
from itertools import groupby
from contextlib import asynccontextmanager
from ezstorages import money, models, schemas, database, exceptions
from sqlalchemy import Select, ColumnElement, func, select
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession

_CURRENCY = TypeAdapter(schemas.Currency)
_ALL_DATES = schemas.ReportFilter()
_MAX_ACTOR_LENGTH = 255


def _dates(filters: schemas.ReportFilter) -> ColumnElement[bool]:
    condition = models.Entry.date <= filters.end
    if filters.start is not None:
        condition &= models.Entry.date >= filters.start
    return condition


def _posting(line: models.Line) -> schemas.Posting:
    return schemas.Posting(
        account_id=line.account_id,
        amount=money.amount(line.units),
        cost_center=line.cost_center,
        currency=line.currency,
        foreign_amount=money.amount(line.foreign_units) if line.foreign_units is not None else None,
    )


class Accounting:
    """Operate on one host-authorized ledger inside a caller-owned transaction."""

    def __init__(self, session: AsyncSession, ledger_id: UUID, *, actor: str) -> None:
        """Bind a host-authorized ledger and actor to a caller-owned session.

        Raises:
            ValueError: The actor is blank or longer than 255 characters.

        """
        if not actor.strip() or len(actor) > _MAX_ACTOR_LENGTH:
            msg = f"Actor must contain 1-{_MAX_ACTOR_LENGTH} characters"
            raise ValueError(msg)
        self._session = session
        self._ledger_id = ledger_id
        self._actor = actor

    @property
    def ledger_id(self) -> UUID:
        """The accounting scope selected for this service."""
        return self._ledger_id

    def _check(self) -> None:
        if not self._session.in_transaction():
            msg = "Begin a host transaction before using accounting"
            raise exceptions.AccountingError(msg)

    @asynccontextmanager
    async def _operation(self) -> AsyncGenerator[None]:
        self._check()
        await database.prepare_write(self._session)
        async with self._session.begin_nested():
            yield

    async def _prepare_read(self) -> None:
        self._check()
        await self._lock_ledger()

    async def _lock_ledger(self) -> models.Ledger:
        ledger = await self._session.scalar(
            select(models.Ledger).where(models.Ledger.id == self.ledger_id).with_for_update().execution_options(populate_existing=True),
        )
        if ledger is None:
            msg = "Ledger not found"
            raise exceptions.AccountingError(msg)
        return ledger

    async def _entries(self, condition: ColumnElement[bool]) -> tuple[schemas.Entry, ...]:
        query = (
            select(models.Entry, models.Line)
            .join(models.Line, models.Line.entry_id == models.Entry.id)
            .where(models.Entry.ledger_id == self.ledger_id, models.Line.ledger_id == self.ledger_id, condition)
            .order_by(models.Entry.date, models.Entry.recorded_at, models.Entry.id, models.Line.position)
            .execution_options(populate_existing=True)
        )
        result = await self._session.execute(query)
        entries = []
        for entry, rows in groupby(result, key=operator.itemgetter(0)):
            entries.append(
                schemas.Entry(
                    id=entry.id,
                    ledger_id=entry.ledger_id,
                    date=entry.date,
                    key=entry.key,
                    description=entry.description,
                    recorded_at=entry.recorded_at,
                    actor=entry.actor,
                    reversal_of=entry.reversal_of,
                    postings=tuple(_posting(line) for _, line in rows),
                ),
            )
        return tuple(entries)

    async def create_ledger(self, *, currency: str | None = None) -> None:
        """Create the ledger selected by the host."""
        async with self._operation():
            if currency is not None:
                currency = _CURRENCY.validate_python(currency)
            self._session.add(models.Ledger(id=self.ledger_id, currency=currency))

    async def create_account(
        self,
        config: schemas.AccountConfig | None = None,
        *,
        code: str | None = None,
        name: str | None = None,
        kind: schemas.AccountKind = "unclassified",
    ) -> schemas.Account:
        """Add an account with a fixed code.

        Returns:
            The account with its ledger and account IDs.

        Raises:
            AccountingError: The code is missing or individual fields accompany a config.

        """
        if config is None:
            if code is None:
                msg = "Specify an account code"
                raise exceptions.AccountingError(msg)
            config = schemas.AccountConfig(code=code, name=name, kind=kind)
        elif code is not None or name is not None or kind != "unclassified":
            msg = "Supply either AccountConfig or account fields"
            raise exceptions.AccountingError(msg)
        async with self._operation():
            await self._lock_ledger()
            account = models.Account(ledger_id=self.ledger_id, **config.model_dump())
            self._session.add(account)
            return schemas.Account.model_validate(account)

    async def chart(self) -> tuple[schemas.Account, ...]:
        """Read the ledger's chart of accounts.

        Returns:
            All accounts in code order, including unused accounts.

        """
        await self._prepare_read()
        query = select(models.Account).where(models.Account.ledger_id == self.ledger_id).order_by(models.Account.code)
        accounts = await self._session.scalars(query)
        return tuple(schemas.Account.model_validate(account) for account in accounts)

    async def _require_accounts(self, requested: set[UUID]) -> None:
        count = await self._session.scalar(
            select(func.count())
            .select_from(models.Account)
            .where(models.Account.ledger_id == self.ledger_id, models.Account.id.in_(requested)),
        )
        if count != len(requested):
            msg = "Account must belong to this ledger"
            raise exceptions.AccountingError(msg)

    def _closed_periods(self, start: date, end: date) -> Select[tuple[models.ClosedPeriod]]:
        period = models.ClosedPeriod
        return select(period).where(period.ledger_id == self.ledger_id, period.start <= end, period.end >= start)

    async def close_period(self, start: date, end: date) -> schemas.ClosedPeriod:
        """Lock an inclusive fiscal period against further postings.

        Returns:
            The new lock or the original lock for an identical range.

        Raises:
            AccountingError: The range is inverted or overlaps a different lock.

        """
        if start > end:
            msg = "Period start must not exceed end"
            raise exceptions.AccountingError(msg)
        async with self._operation():
            await self._lock_ledger()
            overlap = await self._session.scalar(self._closed_periods(start, end).limit(1))
            if overlap is not None:
                if (overlap.start, overlap.end) == (start, end):
                    return schemas.ClosedPeriod.model_validate(overlap)
                msg = "Period overlaps an existing close"
                raise exceptions.AccountingError(msg)
            record = models.ClosedPeriod(ledger_id=self.ledger_id, start=start, end=end, actor=self._actor, recorded_at=datetime.now(UTC))
            self._session.add(record)
            return schemas.ClosedPeriod.model_validate(record)

    async def closed_periods(self) -> tuple[schemas.ClosedPeriod, ...]:
        """List fiscal locks and their authors.

        Returns:
            Closed periods ordered by start date.

        """
        await self._prepare_read()
        period = models.ClosedPeriod
        records = await self._session.scalars(select(period).where(period.ledger_id == self.ledger_id).order_by(period.start))
        return tuple(schemas.ClosedPeriod.model_validate(record) for record in records)

    async def transfer(
        self,
        *,
        debit: schemas.Account,
        credit: schemas.Account,
        amount: Decimal | str | int,
        cost_center: str | None = None,
        **header: Unpack[schemas.JournalHeader],
    ) -> schemas.Entry:
        """Transfer funds using the supplied date, key and description.

        Returns:
            The posted entry with the debit first.

        Raises:
            AccountingError: The amount is not positive, accounts coincide or posting fails validation.

        """
        value = money.decimal(amount)
        if value <= 0 or debit.id == credit.id:
            msg = "Transfer requires a positive amount and distinct accounts"
            raise exceptions.AccountingError(msg)
        return await self.post(
            schemas.Journal(
                **header,
                postings=(
                    schemas.Posting(account_id=debit.id, amount=value, cost_center=cost_center),
                    schemas.Posting(account_id=credit.id, amount=value.copy_negate(), cost_center=cost_center),
                ),
            ),
        )

    async def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Offset an entry once without modifying its history.

        Returns:
            A linked entry with opposite base and source amounts.

        Raises:
            AccountingError: The original is missing, already reversed or dated after the reversal.

        """
        self._check()
        entries = await self._entries(models.Entry.id == entry_id)
        if not entries:
            msg = "Journal entry not found"
            raise exceptions.AccountingError(msg)
        original = entries[0]
        if date < original.date:
            msg = "Reversal cannot precede its original"
            raise exceptions.AccountingError(msg)
        postings = tuple(
            line.model_copy(
                update={
                    "amount": line.amount.copy_negate(),
                    "foreign_amount": line.foreign_amount.copy_negate() if line.foreign_amount is not None else None,
                },
            )
            for line in original.postings
        )
        return await self._post(schemas.Journal(date=date, key=key, description=description, postings=postings), entry_id)

    async def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced journal to this ledger.

        Returns:
            The posted entry or the original entry on an identical retry.

        """
        return await self._post(journal, None)

    async def _post(self, journal: schemas.Journal, reversal_of: UUID | None) -> schemas.Entry:
        async with self._operation():
            ledger = await self._lock_ledger()
            amounts = tuple(money.units(posting.amount) for posting in journal.postings)
            if not amounts or 0 in amounts or sum(amounts) != 0:
                msg = "At least two nonzero postings must sum exactly to zero"
                raise exceptions.AccountingError(msg)
            entries = await self._entries(models.Entry.key == journal.key)
            if entries:
                existing = entries[0]
                if (
                    existing.date != journal.date
                    or existing.description != journal.description
                    or existing.postings != journal.postings
                    or existing.actor != self._actor
                    or existing.reversal_of != reversal_of
                ):
                    msg = "Idempotency key was used with a different payload or actor"
                    raise exceptions.IdempotencyError(msg)
                return existing
            if await self._session.scalar(select(self._closed_periods(journal.date, journal.date).exists())):
                msg = "Cannot post to a closed period"
                raise exceptions.AccountingError(msg)
            if reversal_of is not None and await self._session.scalar(
                select(models.Entry.id).where(models.Entry.ledger_id == self.ledger_id, models.Entry.reversal_of == reversal_of),
            ):
                msg = "Entry already reversed"
                raise exceptions.AccountingError(msg)
            for line in journal.postings:
                if line.currency and (not ledger.currency or ledger.currency == line.currency):
                    msg = "Foreign postings require a distinct ledger currency"
                    raise exceptions.AccountingError(msg)
            await self._require_accounts({posting.account_id for posting in journal.postings})
            entry = schemas.Entry(
                date=journal.date,
                key=journal.key,
                description=journal.description,
                reversal_of=reversal_of,
                id=uuid4(),
                ledger_id=self.ledger_id,
                recorded_at=datetime.now(UTC),
                actor=self._actor,
                postings=tuple(
                    posting.model_copy(update={"amount": money.amount(value)})
                    for posting, value in zip(journal.postings, amounts, strict=True)
                ),
            )
            await self._insert(entry, amounts)
            return entry

    async def _insert(self, entry: schemas.Entry, amounts: tuple[int, ...]) -> None:
        self._session.add(models.Entry(**entry.model_dump(exclude={"postings"})))
        # Flush the header before its foreign-key lines.
        await self._session.flush()
        for position, (posting, value) in enumerate(zip(entry.postings, amounts, strict=True)):
            line = models.Line(
                ledger_id=entry.ledger_id,
                entry_id=entry.id,
                position=position,
                account_id=posting.account_id,
                units=value,
                cost_center=posting.cost_center,
                currency=posting.currency,
                foreign_units=money.units(posting.foreign_amount) if posting.foreign_amount is not None else None,
            )
            self._session.add(line)

    async def balance(self, account: schemas.Account, filters: schemas.ReportFilter = _ALL_DATES) -> Decimal:
        """Calculate movement for one account.

        Returns:
            Debits minus credits within the selected range and cost center.

        """
        await self._prepare_read()
        await self._require_accounts({account.id})
        query = self._movements(filters).where(models.Line.account_id == account.id).with_only_columns(models.Line.units)
        result = await self._session.stream_scalars(query)
        net = 0
        async for units in result:
            net += units
        return money.amount(net)

    async def journal(self, filters: schemas.ReportFilter = _ALL_DATES) -> tuple[schemas.Entry, ...]:
        """Read journals within the inclusive date range.

        Returns:
            Complete entries, including all lines when any line matches the cost center.

        """
        await self._prepare_read()
        condition = _dates(filters)
        if filters.cost_center is not None:
            matching = select(models.Line.entry_id).where(
                models.Line.ledger_id == self.ledger_id,
                models.Line.cost_center == filters.cost_center,
            )
            condition &= models.Entry.id.in_(matching)
        return await self._entries(condition)

    def _movements(self, filters: schemas.ReportFilter) -> Select[tuple[UUID, int]]:
        query = (
            select(models.Line.account_id, models.Line.units)
            .join(models.Entry, models.Entry.id == models.Line.entry_id)
            .where(models.Entry.ledger_id == self.ledger_id, models.Line.ledger_id == self.ledger_id, _dates(filters))
        )
        if filters.cost_center is not None:
            query = query.where(models.Line.cost_center == filters.cost_center)
        return query

    async def trial_balance(self, filters: schemas.ReportFilter = _ALL_DATES) -> tuple[schemas.Balance, ...]:
        """Aggregate movements in exact minor units.

        Returns:
            Gross debits, gross credits and net movement for each account in code order.

        """
        accounts = await self.chart()
        if not accounts:
            return ()
        result = await self._session.stream(self._movements(filters))
        movements: dict[UUID, tuple[int, int]] = {}
        async for account_id, units in result:
            debit, credit = movements.get(account_id, (0, 0))
            movements[account_id] = (debit + max(units, 0), credit + max(-units, 0))
        balances = []
        for account in accounts:
            debit_units, credit_units = movements.get(account.id, (0, 0))
            balances.append(
                schemas.Balance(
                    account=account,
                    debit=money.amount(debit_units),
                    credit=money.amount(credit_units),
                    net=money.amount(debit_units - credit_units),
                ),
            )
        return tuple(balances)
