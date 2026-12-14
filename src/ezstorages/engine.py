import datetime as dt
from uuid import UUID
from datetime import date
from pydantic import TypeAdapter
from sqlmodel import col
from contextlib import contextmanager
from ezstorages import models, schemas
from sqlalchemy import ColumnElement, exists
from sqlalchemy.orm import Session
from collections.abc import Sequence, Generator
from ezstorages.types import Money, AccountCode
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


class Ledger:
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
            driver = connection.connection.driver_connection
            if driver is not None and not driver.in_transaction:
                connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            if not connection.exec_driver_sql("PRAGMA foreign_keys").scalar():
                msg = "Enable SQLite foreign_keys before the transaction with sqlite.configure(engine)"
                raise ValueError(msg)
            # Reserve the writer before checking event IDs and closed periods.
            connection.exec_driver_sql("UPDATE accounting_closed_periods SET start = start WHERE 0")
            if driver is None or not driver.in_transaction:
                msg = "SQLite accounting writes require an outer transaction"
                raise ValueError(msg)
        with self._session.begin_nested():
            if connection.dialect.name == "postgresql":
                self._session.connection().exec_driver_sql("LOCK TABLE accounting_closed_periods IN SHARE ROW EXCLUSIVE MODE")
            yield

    def close_period(self, start: date, end: date) -> models.ClosedPeriod:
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

    def closed_periods(self) -> tuple[models.ClosedPeriod, ...]:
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
        amount: Money,
        id: UUID,  # ruff: ignore[builtin-argument-shadowing]
        description: str,
        date: date | None = None,
    ) -> models.Entry:
        """Transfer a positive number of minor units between distinct accounts.

        Returns:
            The posted entry with the debit first.

        Raises:
            ValueError: The amount is not positive or the accounts coincide.

        """
        debit_line = schemas.Posting(account=debit, amount=amount)
        if debit_line.amount < 0:
            msg = "Transfer amount must be positive"
            raise ValueError(msg)
        credit_line = schemas.Posting(account=credit, amount=-debit_line.amount)
        if debit_line.account == credit_line.account:
            msg = "Transfer requires distinct accounts"
            raise ValueError(msg)
        if date is None:
            date = dt.date.today()  # ruff: ignore[call-date-today]
        journal = schemas.Journal(id=id, date=date, description=description, postings=(debit_line, credit_line))
        return self._post(journal)

    def reverse(self, entry_id: UUID, *, date: date, id: UUID, description: str) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Offset an existing entry once, on or after its original date.

        Returns:
            A linked entry with opposite amounts.

        """
        with self._operation():
            journal = journals.reversal(self._session, entry_id, date=date, reversal_id=id, description=description)
            return journals.post(self._session, journal, reversal_of=entry_id)

    def post(self, *, id: UUID, date: date, description: str, postings: Sequence[tuple[str, Money]]) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Append a balanced journal to this ledger.

        Returns:
            The posted entry or the original entry on an identical retry.

        """
        lines = tuple(schemas.Posting(account=account, amount=amount) for account, amount in postings)
        journal = schemas.Journal(id=id, date=date, description=description, postings=lines)
        return self._post(journal)

    def _post(self, journal: schemas.Journal) -> models.Entry:
        with self._operation():
            return journals.post(self._session, journal)

    def entry(self, entry_id: UUID) -> models.Entry | None:
        """Look up an event in the current ledger.

        Returns:
            The entry with this UUID, or None if it has not been posted.

        """
        self._require_transaction()
        return journals.find(self._session, entry_id)

    def balance(self, account: str, *, start: date | None = None, end: date = date.max) -> int:
        """Calculate movement for a code, returning zero when no postings match.

        Returns:
            Debits minus credits in minor units within the selected date range.

        """
        dates = _dates(start, end)
        code = _ACCOUNT.validate_python(account)
        self._require_transaction()
        return balances.balance(self._session, code, dates)

    def journal(self, *, account: str | None = None, start: date | None = None, end: date = date.max) -> tuple[models.Entry, ...]:
        """Read journals within the inclusive date range.

        Returns:
            Complete entries in chronological order.

        """
        dates = _dates(start, end)
        if account is not None:
            code = _ACCOUNT.validate_python(account)
            dates.append(exists().where(col(models.Posting.entry_id) == col(models.Entry.id), col(models.Posting.account) == code))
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
