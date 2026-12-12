from uuid import UUID, uuid4
from decimal import Decimal
from datetime import UTC, date, datetime
from pydantic import TypeAdapter
from ezstorage import money, models, schemas, database, exceptions
from itertools import chain, groupby
from contextlib import asynccontextmanager
from sqlalchemy import select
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
        await database.prepare_write(self._session)
        async with self._session.begin_nested():
            yield

    async def _ledger(self) -> models.Ledger:
        self._check()
        ledger = await self._session.scalar(
            select(models.Ledger).where(models.Ledger.id == self.ledger_id).with_for_update().execution_options(populate_existing=True)
        )
        if ledger is None:
            raise exceptions.AccountingError("Ledger not found")
        return ledger

    async def _entries(
        self, *, entry_id: UUID | None = None, key: str | None = None, filters: schemas.ReportFilter | None = None
    ) -> tuple[schemas.Entry, ...]:
        query = (
            select(models.Entry, models.Line)
            .join(models.Line, models.Line.entry_id == models.Entry.id)
            .where(models.Entry.ledger_id == self.ledger_id)
            .order_by(models.Entry.date, models.Entry.recorded_at, models.Entry.id, models.Line.position)
            .execution_options(populate_existing=True)
        )
        if entry_id is not None:
            query = query.where(models.Entry.id == entry_id)
        if key is not None:
            query = query.where(models.Entry.key == key)
        if filters is not None:
            query = query.where(models.Entry.date <= filters.end)
            if filters.start is not None:
                query = query.where(models.Entry.date >= filters.start)
            if filters.cost_center is not None:
                matching = select(models.Line.entry_id).where(
                    models.Line.ledger_id == self.ledger_id, models.Line.cost_center == filters.cost_center
                )
                query = query.where(models.Entry.id.in_(matching))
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
                    reversal_of=entry.reversal_of,
                    postings=tuple(
                        schemas.Posting(
                            account_id=line.account_id,
                            amount=money.amount(line.units),
                            cost_center=line.cost_center,
                            currency=line.currency,
                            foreign_amount=money.amount(line.foreign_units) if line.foreign_units is not None else None,
                        )
                        for _, line in chain((first,), rows)
                    ),
                )
            )
        return tuple(entries)

    async def create_ledger(self, *, currency: str | None = None) -> None:
        """Create the ledger selected by the host."""
        async with self._operation():
            if currency is not None:
                currency = TypeAdapter(schemas.Currency).validate_python(currency)
            self._session.add(models.Ledger(id=self.ledger_id, currency=currency))

    async def create_account(
        self,
        config: schemas.AccountConfig | None = None,
        *,
        code: str | None = None,
        name: str | None = None,
        kind: schemas.AccountKind = "unclassified",
    ) -> schemas.Account:
        """Add an account with a fixed code."""
        if config is None:
            if code is None:
                raise exceptions.AccountingError("Specify an account code")
            config = schemas.AccountConfig(code=code, name=name, kind=kind)
        elif code is not None or name is not None or kind != "unclassified":
            raise exceptions.AccountingError("Supply either AccountConfig or account fields")
        async with self._operation():
            await self._ledger()
            account = models.Account(ledger_id=self.ledger_id, **config.model_dump())
            self._session.add(account)
            return schemas.Account.model_validate(account)

    async def chart(self) -> tuple[schemas.Account, ...]:
        """List the chart of accounts in code order."""
        await self._ledger()
        accounts = await self._session.scalars(
            select(models.Account).where(models.Account.ledger_id == self.ledger_id).order_by(models.Account.code)
        )
        return tuple(schemas.Account.model_validate(account) for account in accounts)

    async def close_period(self, start: date, end: date) -> schemas.ClosedPeriod:
        """Lock an inclusive fiscal period against further postings."""
        if start > end:
            raise exceptions.AccountingError("Period start must not exceed end")
        async with self._operation():
            await self._ledger()
            period = models.ClosedPeriod
            overlap = await self._session.scalar(
                select(period).where(period.ledger_id == self.ledger_id, period.start <= end, period.end >= start)
            )
            if overlap is not None:
                if (overlap.start, overlap.end) == (start, end):
                    return schemas.ClosedPeriod.model_validate(overlap)
                raise exceptions.AccountingError("Period overlaps an existing close")
            record = period(ledger_id=self.ledger_id, start=start, end=end, actor=self._actor, recorded_at=datetime.now(UTC))
            self._session.add(record)
            return schemas.ClosedPeriod.model_validate(record)

    async def closed_periods(self) -> tuple[schemas.ClosedPeriod, ...]:
        """List fiscal locks and their authors."""
        await self._ledger()
        period = models.ClosedPeriod
        records = await self._session.scalars(select(period).where(period.ledger_id == self.ledger_id).order_by(period.start))
        return tuple(schemas.ClosedPeriod.model_validate(record) for record in records)

    async def transfer(
        self,
        *,
        date: date,
        key: str,
        description: str,
        debit: schemas.Account,
        credit: schemas.Account,
        amount: Decimal | str | int,
        cost_center: str | None = None,
    ) -> schemas.Entry:
        """Post a positive amount between two accounts."""
        value = money.decimal(amount)
        if value <= 0 or debit.id == credit.id:
            raise exceptions.AccountingError("Transfer requires a positive amount and distinct accounts")
        return await self.post(
            schemas.Journal(
                date=date,
                key=key,
                description=description,
                postings=(
                    schemas.Posting(account_id=debit.id, amount=value, cost_center=cost_center),
                    schemas.Posting(account_id=credit.id, amount=value.copy_negate(), cost_center=cost_center),
                ),
            )
        )

    async def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Offset an entry once, preserving the original and its source amounts."""
        self._check()
        entries = await self._entries(entry_id=entry_id)
        if not entries:
            raise exceptions.AccountingError("Journal entry not found")
        original = entries[0]
        if date < original.date:
            raise exceptions.AccountingError("Reversal cannot precede its original")
        postings = tuple(
            line.model_copy(
                update={
                    "amount": line.amount.copy_negate(),
                    "foreign_amount": line.foreign_amount.copy_negate() if line.foreign_amount is not None else None,
                }
            )
            for line in original.postings
        )
        return await self._post(schemas.Journal(date=date, key=key, description=description, postings=postings), entry_id)

    async def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced entry, or return an identical idempotent submission."""
        return await self._post(journal, None)

    async def _post(self, journal: schemas.Journal, reversal_of: UUID | None) -> schemas.Entry:
        async with self._operation():
            ledger = await self._ledger()
            amounts = tuple(money.units(posting.amount) for posting in journal.postings)
            if len(amounts) < 2 or any(value == 0 for value in amounts) or sum(amounts) != 0:
                raise exceptions.AccountingError("At least two nonzero postings must sum exactly to zero")
            entries = await self._entries(key=journal.key)
            if entries:
                existing = entries[0]
                if (
                    existing.date != journal.date
                    or existing.description != journal.description
                    or existing.postings != journal.postings
                    or existing.actor != self._actor
                    or existing.reversal_of != reversal_of
                ):
                    raise exceptions.IdempotencyError("Idempotency key was used with a different payload or actor")
                return existing
            period = models.ClosedPeriod
            if await self._session.scalar(
                select(period).where(period.ledger_id == self.ledger_id, period.start <= journal.date, period.end >= journal.date)
            ):
                raise exceptions.AccountingError("Cannot post to a closed period")
            if reversal_of is not None and await self._session.scalar(
                select(models.Entry.id).where(models.Entry.ledger_id == self.ledger_id, models.Entry.reversal_of == reversal_of)
            ):
                raise exceptions.AccountingError("Entry already reversed")
            for line in journal.postings:
                if line.currency and (not ledger.currency or ledger.currency == line.currency):
                    raise exceptions.AccountingError("Foreign postings require a distinct ledger currency")
            requested = {posting.account_id for posting in journal.postings}
            account_ids = await self._session.scalars(
                select(models.Account.id).where(models.Account.ledger_id == self.ledger_id, models.Account.id.in_(requested))
            )
            if set(account_ids) != requested:
                raise exceptions.AccountingError("Posting account must belong to this ledger")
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
            self._session.add(models.Entry(**entry.model_dump(exclude={"postings"})))
            # No ORM relationships are needed; flush the header before its foreign-key lines.
            await self._session.flush()
            for position, (posting, value) in enumerate(zip(journal.postings, amounts, strict=True)):
                self._session.add(
                    models.Line(
                        ledger_id=self.ledger_id,
                        entry_id=entry.id,
                        position=position,
                        account_id=posting.account_id,
                        units=value,
                        cost_center=posting.cost_center,
                        currency=posting.currency,
                        foreign_units=money.units(posting.foreign_amount) if posting.foreign_amount is not None else None,
                    )
                )
            return entry

    async def balance(self, account: schemas.Account, filters: schemas.ReportFilter = schemas.ReportFilter()) -> Decimal:
        """Return debit minus credit for one account."""
        for row in await self.trial_balance(filters):
            if row.account.id == account.id:
                return row.net
        raise exceptions.AccountingError("Account must belong to this ledger")

    async def journal(self, filters: schemas.ReportFilter = schemas.ReportFilter()) -> tuple[schemas.Entry, ...]:
        """Return whole ledger entries within the inclusive date range."""
        await self._ledger()
        return await self._entries(filters=filters)

    async def trial_balance(self, filters: schemas.ReportFilter = schemas.ReportFilter()) -> tuple[schemas.Balance, ...]:
        """Return ledger account movements aggregated in exact minor units."""
        accounts = await self.chart()
        query = (
            select(models.Line.account_id, models.Line.units)
            .join(models.Entry, models.Entry.id == models.Line.entry_id)
            .where(models.Entry.ledger_id == self.ledger_id, models.Line.ledger_id == self.ledger_id, models.Entry.date <= filters.end)
        )
        if filters.start is not None:
            query = query.where(models.Entry.date >= filters.start)
        if filters.cost_center is not None:
            query = query.where(models.Line.cost_center == filters.cost_center)
        result = await self._session.stream(query)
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
                )
            )
        return tuple(balances)
