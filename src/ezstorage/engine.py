from uuid import UUID, uuid4
from decimal import Decimal
from datetime import UTC, date, datetime
from pydantic import TypeAdapter
from ezstorage import money, models, schemas, database
from contextlib import contextmanager
from sqlalchemy import Select, ColumnElement, func, select
from sqlalchemy.orm import Session, joinedload
from collections.abc import Generator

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
    """Operate on the database's books inside a caller-owned transaction."""

    def __init__(self, session: Session, *, actor: str) -> None:
        """Bind the actor to a caller-owned session.

        Raises:
            ValueError: The actor is blank or longer than 255 characters.

        """
        if not actor.strip() or len(actor) > _MAX_ACTOR_LENGTH:
            msg = f"Actor must contain 1-{_MAX_ACTOR_LENGTH} characters"
            raise ValueError(msg)
        self._session = session
        self._actor = actor

    def _check(self) -> None:
        if not self._session.in_transaction():
            msg = "Begin a host transaction before using accounting"
            raise ValueError(msg)

    @contextmanager
    def _operation(self) -> Generator[None]:
        self._check()
        database.prepare_write(self._session)
        with self._session.begin_nested():
            yield

    def _settings(self) -> models.Settings:
        self._check()
        settings = self._session.scalar(
            select(models.Settings).with_for_update().execution_options(populate_existing=True),
        )
        if settings is None:
            msg = "Books not initialized; call initialize() once on a new database"
            raise ValueError(msg)
        return settings

    def _entries(self, condition: ColumnElement[bool], source_id: UUID) -> tuple[schemas.Entry, ...]:
        query = (
            select(models.Entry)
            .options(joinedload(models.Entry.lines))
            .where(condition)
            .order_by(models.Entry.date, models.Entry.recorded_at, models.Entry.id)
            .execution_options(populate_existing=True)
        )
        result = self._session.scalars(query)
        return tuple(
            schemas.Entry(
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
            for entry in result.unique()
        )

    def initialize(self, *, currency: str | None = None) -> None:
        """Set up the database's only set of books once."""
        with self._operation():
            if currency is not None:
                currency = _CURRENCY.validate_python(currency)
            self._session.add(models.Settings(currency=currency))

    def create_account(
        self,
        *,
        code: str,
        name: str | None = None,
        kind: schemas.AccountKind = "unclassified",
        account_id: UUID | None = None,
    ) -> schemas.Account:
        """Add a host-defined account to the existing books.

        Returns:
            The account ready for posting.

        """
        with self._operation():
            settings = self._settings()
            account = schemas.Account(
                source_id=settings.source_id,
                id=uuid4() if account_id is None else account_id,
                code=code,
                name=name,
                kind=kind,
            )
            self._session.add(models.Account(**account.model_dump(exclude={"source_id"})))
            return account

    def chart(self) -> tuple[schemas.Account, ...]:
        """Read the ledger's chart of accounts.

        Returns:
            All accounts in code order, including unused accounts.

        """
        settings = self._settings()
        query = select(models.Account.__table__).order_by(models.Account.code)
        accounts = self._session.execute(query)
        return tuple(schemas.Account(source_id=settings.source_id, **row) for row in accounts.mappings())

    def _require_accounts(self, requested: set[UUID]) -> None:
        count = self._session.scalar(
            select(func.count()).select_from(models.Account).where(models.Account.id.in_(requested)),
        )
        if count != len(requested):
            msg = "Account must belong to this ledger"
            raise ValueError(msg)

    @staticmethod
    def _closed_periods(start: date, end: date) -> Select[tuple[models.ClosedPeriod]]:
        period = models.ClosedPeriod
        return select(period).where(period.start <= end, period.end >= start)

    def close_period(self, start: date, end: date) -> schemas.ClosedPeriod:
        """Lock an inclusive fiscal period against further postings.

        Returns:
            The new lock or the original lock for an identical range.

        Raises:
            ValueError: The range is inverted or overlaps a different lock.

        """
        if start > end:
            msg = "Period start must not exceed end"
            raise ValueError(msg)
        with self._operation():
            self._settings()
            overlap = self._session.scalar(self._closed_periods(start, end).limit(1))
            if overlap is not None:
                if (overlap.start, overlap.end) == (start, end):
                    return schemas.ClosedPeriod.model_validate(overlap)
                msg = "Period overlaps an existing close"
                raise ValueError(msg)
            record = models.ClosedPeriod(start=start, end=end, actor=self._actor, recorded_at=datetime.now(UTC))
            self._session.add(record)
            return schemas.ClosedPeriod.model_validate(record)

    def closed_periods(self) -> tuple[schemas.ClosedPeriod, ...]:
        """List fiscal locks and their authors.

        Returns:
            Closed periods ordered by start date.

        """
        self._settings()
        period = models.ClosedPeriod
        records = self._session.scalars(select(period).order_by(period.start))
        return tuple(schemas.ClosedPeriod.model_validate(record) for record in records)

    def transfer(  # ruff: ignore[too-many-arguments]
        self,
        *,
        debit: schemas.Account,
        credit: schemas.Account,
        amount: Decimal | str | int,
        date: date,
        key: str,
        description: str,
        cost_center: str | None = None,
    ) -> schemas.Entry:
        """Transfer funds using the supplied date, key and description.

        Returns:
            The posted entry with the debit first.

        Raises:
            ValueError: The amount is not positive, accounts coincide or posting fails validation.

        """
        value = money.decimal(amount)
        if value <= 0 or debit.id == credit.id:
            msg = "Transfer requires a positive amount and distinct accounts"
            raise ValueError(msg)
        return self._post(
            schemas.Journal(
                date=date,
                key=key,
                description=description,
                postings=(
                    schemas.Posting(account_id=debit.id, amount=value, cost_center=cost_center),
                    schemas.Posting(account_id=credit.id, amount=value.copy_negate(), cost_center=cost_center),
                ),
            ),
            accounts=(debit, credit),
        )

    def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Offset an entry once without modifying its history.

        Returns:
            A linked entry with opposite base and source amounts.

        Raises:
            ValueError: The original is missing, already reversed or dated after the reversal.

        """
        settings = self._settings()
        entries = self._entries(models.Entry.id == entry_id, settings.source_id)
        if not entries:
            msg = "Journal entry not found"
            raise ValueError(msg)
        original = entries[0]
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
        return self._post(schemas.Journal(date=date, key=key, description=description, postings=postings), entry_id)

    def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced journal to this ledger.

        Returns:
            The posted entry or the original entry on an identical retry.

        """
        return self._post(journal)

    def _post(
        self,
        journal: schemas.Journal,
        reversal_of: UUID | None = None,
        *,
        accounts: tuple[schemas.Account, ...] = (),
    ) -> schemas.Entry:
        with self._operation():
            settings = self._settings()
            if any(account.source_id != settings.source_id for account in accounts):
                msg = "Account must belong to this ledger"
                raise ValueError(msg)
            amounts = tuple(money.units(posting.amount) for posting in journal.postings)
            if not amounts or 0 in amounts or sum(amounts) != 0:
                msg = "At least two nonzero postings must sum exactly to zero"
                raise ValueError(msg)
            entries = self._entries(models.Entry.key == journal.key, settings.source_id)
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
                    raise ValueError(msg)
                return existing
            if self._session.scalar(select(self._closed_periods(journal.date, journal.date).exists())):
                msg = "Cannot post to a closed period"
                raise ValueError(msg)
            if reversal_of is not None and self._session.scalar(
                select(models.Entry.id).where(models.Entry.reversal_of == reversal_of),
            ):
                msg = "Entry already reversed"
                raise ValueError(msg)
            for line in journal.postings:
                if line.currency and (not settings.currency or settings.currency == line.currency):
                    msg = "Foreign postings require a distinct ledger currency"
                    raise ValueError(msg)
            self._require_accounts({posting.account_id for posting in journal.postings})
            entry = schemas.Entry(
                date=journal.date,
                key=journal.key,
                description=journal.description,
                reversal_of=reversal_of,
                id=uuid4(),
                source_id=settings.source_id,
                recorded_at=datetime.now(UTC),
                actor=self._actor,
                postings=tuple(
                    posting.model_copy(update={"amount": money.amount(value)})
                    for posting, value in zip(journal.postings, amounts, strict=True)
                ),
            )
            self._insert(entry, amounts)
            return entry

    def _insert(self, entry: schemas.Entry, amounts: tuple[int, ...]) -> None:
        self._session.add(models.Entry(**entry.model_dump(exclude={"postings", "source_id"})))
        # Flush the header before its foreign-key lines.
        self._session.flush()
        for position, (posting, value) in enumerate(zip(entry.postings, amounts, strict=True)):
            line = models.Line(
                entry_id=entry.id,
                position=position,
                account_id=posting.account_id,
                units=value,
                cost_center=posting.cost_center,
                currency=posting.currency,
                foreign_units=money.units(posting.foreign_amount) if posting.foreign_amount is not None else None,
            )
            self._session.add(line)

    def balance(self, account: schemas.Account, filters: schemas.ReportFilter = _ALL_DATES) -> Decimal:
        """Calculate movement for one account.

        Returns:
            Debits minus credits within the selected range and cost center.

        Raises:
            ValueError: The account belongs to another database.

        """
        settings = self._settings()
        if account.source_id != settings.source_id:
            msg = "Account must belong to this ledger"
            raise ValueError(msg)
        self._require_accounts({account.id})
        query = self._movements(filters).where(models.Line.account_id == account.id).with_only_columns(models.Line.units)
        result = self._session.scalars(query)
        net = 0
        for units in result:
            net += units
        return money.amount(net)

    def journal(self, filters: schemas.ReportFilter = _ALL_DATES) -> tuple[schemas.Entry, ...]:
        """Read journals within the inclusive date range.

        Returns:
            Complete entries, including all lines when any line matches the cost center.

        """
        settings = self._settings()
        condition = _dates(filters)
        if filters.cost_center is not None:
            matching = select(models.Line.entry_id).where(
                models.Line.cost_center == filters.cost_center,
            )
            condition &= models.Entry.id.in_(matching)
        return self._entries(condition, settings.source_id)

    @staticmethod
    def _movements(filters: schemas.ReportFilter) -> Select[tuple[UUID, int]]:
        query = (
            select(models.Line.account_id, models.Line.units)
            .join(models.Entry, models.Entry.id == models.Line.entry_id)
            .where(_dates(filters))
        )
        if filters.cost_center is not None:
            query = query.where(models.Line.cost_center == filters.cost_center)
        return query

    def trial_balance(self, filters: schemas.ReportFilter = _ALL_DATES) -> tuple[schemas.Balance, ...]:
        """Aggregate movements in exact minor units.

        Returns:
            Gross debits, gross credits and net movement for each account in code order.

        """
        accounts = self.chart()
        if not accounts:
            return ()
        result = self._session.execute(self._movements(filters))
        movements: dict[UUID, tuple[int, int]] = {}
        for account_id, units in result:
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
