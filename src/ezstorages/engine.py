from uuid import UUID
from decimal import Decimal
from datetime import date
from pydantic import TypeAdapter
from sqlmodel import col
from contextlib import contextmanager
from ezstorages import money, models, schemas
from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session
from collections.abc import Generator
from ezstorages.types import AccountCode
from ezstorages.services import periods, balances, journals

_ACCOUNT = TypeAdapter(AccountCode)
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

    def __init__(self, session: Session) -> None:
        """Bind a caller-owned session."""
        self._session = session

    def _require_transaction(self) -> None:
        if not self._session.in_transaction():
            msg = "Begin a host transaction before using accounting"
            raise ValueError(msg)

    @contextmanager
    def _operation(self) -> Generator[None]:
        self._require_transaction()
        connection = self._session.connection()
        if connection.dialect.name == "sqlite":
            if not connection.exec_driver_sql("PRAGMA foreign_keys").scalar():
                msg = "Enable SQLite foreign_keys before beginning host transactions"
                raise ValueError(msg)
            # Reserve the writer before checking retry keys and closed periods.
            connection.exec_driver_sql("UPDATE closed_periods SET start = start WHERE 0")
            driver = connection.connection.driver_connection
            if driver is None or not driver.in_transaction:
                msg = "SQLite accounting writes require an outer transaction"
                raise ValueError(msg)
        with self._session.begin_nested():
            if connection.dialect.name == "postgresql":
                self._session.connection().exec_driver_sql("LOCK TABLE closed_periods IN SHARE ROW EXCLUSIVE MODE")
            yield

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
            return periods.close(self._session, start, end)

    def closed_periods(self) -> tuple[schemas.ClosedPeriod, ...]:
        """List fiscal locks.

        Returns:
            Closed periods ordered by start date.

        """
        self._require_transaction()
        return periods.closed(self._session)

    def transfer(  # ruff: ignore[too-many-arguments]
        self,
        *,
        debit: str,
        credit: str,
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
        return self.post(journal)

    def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Offset an existing entry once, on or after its original date.

        Returns:
            A linked entry with opposite base and source amounts.

        """
        with self._operation():
            journal = journals.reversal(self._session, entry_id, date=date, key=key, description=description)
            return journals.post(self._session, journal, journals.amounts(journal), reversal_of=entry_id)

    def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced journal to this ledger.

        Returns:
            The posted entry or the original entry on an identical retry.

        """
        amounts = journals.amounts(journal)
        with self._operation():
            return journals.post(self._session, journal, amounts)

    def balance(self, account: str, *, start: date | None = None, end: date = date.max) -> Decimal:
        """Calculate movement for a code, returning zero when no lines match.

        Returns:
            Debits minus credits within the selected date range.

        """
        dates = _dates(start, end)
        code = _ACCOUNT.validate_python(account)
        self._require_transaction()
        return balances.balance(self._session, code, dates)

    def journal(self, *, start: date | None = None, end: date = date.max) -> tuple[schemas.Entry, ...]:
        """Read journals within the inclusive date range.

        Returns:
            Complete entries in chronological order.

        """
        dates = _dates(start, end)
        self._require_transaction()
        return journals.read(self._session, dates)

    def trial_balance(self, *, start: date | None = None, end: date = date.max) -> tuple[schemas.Balance, ...]:
        """Aggregate movements in exact minor units.

        Returns:
            Gross debits, gross credits and net movement for each account in code order.

        """
        dates = _dates(start, end)
        self._require_transaction()
        return balances.trial_balance(self._session, dates)
