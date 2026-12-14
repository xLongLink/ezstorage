from uuid import UUID
from decimal import Decimal
from datetime import date
from pydantic import TypeAdapter
from sqlmodel import col
from contextlib import contextmanager
from ezstorages import money, models, schemas, database
from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import Session, SessionTransaction
from collections.abc import Generator
from ezstorages.services import periods, accounts, balances, journals

_CURRENCY = TypeAdapter(schemas.Currency)
_ACTOR = TypeAdapter(schemas.Actor)
_DATE = TypeAdapter(date)


def _dates(start: date | None, end: date) -> list[ColumnElement[bool]]:
    end = _DATE.validate_python(end)
    conditions = []
    if end != date.max:
        conditions.append(col(models.Entry.date) <= end)
    if start is not None:
        start = _DATE.validate_python(start)
        if start > end:
            msg = "Report start must not exceed end"
            raise ValueError(msg)
        conditions.append(col(models.Entry.date) >= start)
    return conditions


class Accounting:
    """Operate on the database's books inside a caller-owned transaction."""

    def __init__(self, session: Session, *, actor: str) -> None:
        """Bind a nonblank actor of up to 255 characters to a caller-owned session."""
        self._session = session
        self._actor = _ACTOR.validate_python(actor)

    def _require_transaction(self) -> None:
        if not self._session.in_transaction():
            msg = "Begin a host transaction before using accounting"
            raise ValueError(msg)

    def _savepoint(self) -> SessionTransaction:
        self._require_transaction()
        database.prepare_write(self._session)
        return self._session.begin_nested()

    @contextmanager
    def _operation(self) -> Generator[models.Settings]:
        with self._savepoint():
            yield self._lock_settings()

    def _lock_settings(self) -> models.Settings:
        self._require_transaction()
        settings = self._session.scalar(
            select(models.Settings).with_for_update().execution_options(populate_existing=True),
        )
        if settings is None:
            msg = "Books not initialized; call initialize() once on a new database"
            raise ValueError(msg)
        return settings

    def initialize(self, *, currency: str | None = None) -> None:
        """Set up the database's only set of books once."""
        with self._savepoint():
            if currency is not None:
                currency = _CURRENCY.validate_python(currency)
            self._session.add(models.Settings(currency=currency))

    def create_account(
        self,
        *,
        code: str,
        name: str | None = None,
        account_id: UUID | None = None,
    ) -> schemas.Account:
        """Add a host-defined account to the existing books.

        Returns:
            The account ready for posting.

        """
        with self._operation() as settings:
            return accounts.create(self._session, settings.source_id, code=code, name=name, account_id=account_id)

    def chart(self) -> tuple[schemas.Account, ...]:
        """Read the ledger's chart of accounts.

        Returns:
            All accounts in code order, including unused accounts.

        """
        settings = self._lock_settings()
        return accounts.chart(self._session, settings.source_id)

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
            return periods.close(self._session, start, end, self._actor)

    def closed_periods(self) -> tuple[schemas.ClosedPeriod, ...]:
        """List fiscal locks and their authors.

        Returns:
            Closed periods ordered by start date.

        """
        self._lock_settings()
        return periods.closed(self._session)

    def transfer(  # ruff: ignore[too-many-arguments]
        self,
        *,
        debit: schemas.Account,
        credit: schemas.Account,
        amount: money.DecimalInput,
        date: date,
        key: str,
        description: str,
    ) -> schemas.Entry:
        """Transfer a positive amount between distinct accounts.

        Returns:
            The posted entry with the debit first.

        """
        journal = journals.transfer(debit=debit, credit=credit, amount=amount, date=date, key=key, description=description)
        amounts = journals.amounts(journal)
        with self._operation() as settings:
            accounts.require_source(settings.source_id, debit, credit)
            return journals.post(self._session, settings, self._actor, journal, amounts)

    def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Offset an existing entry once, on or after its original date.

        Returns:
            A linked entry with opposite base and source amounts.

        """
        with self._operation() as settings:
            journal = journals.reversal(self._session, settings.source_id, entry_id, date=date, key=key, description=description)
            return journals.post(self._session, settings, self._actor, journal, journals.amounts(journal), reversal_of=entry_id)

    def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced journal to this ledger.

        Returns:
            The posted entry or the original entry on an identical retry.

        """
        amounts = journals.amounts(journal)
        with self._operation() as settings:
            return journals.post(self._session, settings, self._actor, journal, amounts)

    def balance(self, account: schemas.Account, *, start: date | None = None, end: date = date.max) -> Decimal:
        """Calculate movement for an account in this database.

        An unknown account or one from another database raises ValueError.

        Returns:
            Debits minus credits within the selected date range.

        """
        dates = _dates(start, end)
        settings = self._lock_settings()
        accounts.require_source(settings.source_id, account)
        return balances.balance(self._session, account.id, dates)

    def journal(self, *, start: date | None = None, end: date = date.max) -> tuple[schemas.Entry, ...]:
        """Read journals within the inclusive date range.

        Returns:
            Complete entries in chronological order.

        """
        dates = _dates(start, end)
        settings = self._lock_settings()
        return journals.read(self._session, settings.source_id, dates)

    def trial_balance(self, *, start: date | None = None, end: date = date.max) -> tuple[schemas.Balance, ...]:
        """Aggregate movements in exact minor units.

        Returns:
            Gross debits, gross credits and net movement for each account in code order.

        """
        dates = _dates(start, end)
        return balances.trial_balance(self._session, self.chart(), dates)
