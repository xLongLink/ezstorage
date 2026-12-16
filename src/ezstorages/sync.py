from uuid import UUID
from typing import overload
from decimal import Decimal
from datetime import date
from pydantic import TypeAdapter
from sqlmodel import col
from itertools import starmap
from contextlib import contextmanager
from ezstorages import models, schemas, expressions
from sqlalchemy import Connection, ColumnElement
from sqlalchemy.orm import Session
from collections.abc import Sequence, Generator
from ezstorages.types import ACCOUNT_CODE, DateInput, AmountInput, AccountingDate, major_units
from ezstorages.services import periods, balances, journals

__all__ = ["Ledger"]

_DATE = TypeAdapter(AccountingDate)


def require_backend(name: str) -> None:
    """Require a database with supported ledger locking.

    Raises:
        ValueError: The database dialect is unsupported.

    """
    if name not in {"sqlite", "postgresql"}:
        msg = "Accounting requires SQLite or PostgreSQL"
        raise ValueError(msg)


def _dates(start: DateInput | None, end: DateInput) -> list[ColumnElement[bool]]:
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

    def __getitem__(self, account: str) -> expressions.Account["Ledger"]:
        """Select an account by code.

        Returns:
            An account reference without accessing the database.

        """
        return expressions.Account(self, ACCOUNT_CODE.validate_python(account))

    def record(
        self,
        transaction: expressions.Transaction,
        *,
        id: UUID,  # ruff: ignore[builtin-argument-shadowing]
        description: str = "",
        date: DateInput | None = None,
    ) -> models.Entry:
        """Record a transaction expression in the caller's session.

        Returns:
            The posted entry or the original entry on an identical retry.

        """
        return self.post(id=id, date=transaction.date_for(self, date), description=description, postings=transaction.postings)

    def _require_transaction(self) -> Connection:
        if not self._session.in_transaction():
            msg = "Begin a host transaction before using accounting"
            raise ValueError(msg)
        connection = self._session.connection()
        require_backend(connection.dialect.name)
        return connection

    @contextmanager
    def _operation(self) -> Generator[None]:
        connection = self._require_transaction()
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
                connection = self._session.connection()
                if connection.get_isolation_level() != "READ COMMITTED":
                    msg = "PostgreSQL accounting writes require READ COMMITTED isolation"
                    raise ValueError(msg)
                # Coordinate with older writers that take SHARE ROW EXCLUSIVE.
                connection.exec_driver_sql("LOCK TABLE accounting_closed_periods IN ROW EXCLUSIVE MODE")
                connection.exec_driver_sql("SELECT pg_advisory_xact_lock('accounting_closed_periods'::regclass::bigint)")
            yield

    def close_period(self, start: DateInput, end: DateInput) -> models.ClosedPeriod:
        """Lock an inclusive fiscal period against further postings.

        Returns:
            The new lock or the original lock for an identical range.

        Raises:
            ValueError: The range is inverted or overlaps a different lock.

        """
        start = _DATE.validate_python(start)
        end = _DATE.validate_python(end)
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

    def reverse(self, entry_id: UUID, *, date: DateInput, id: UUID, description: str) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Offset an existing entry once, on or after its original date.

        Returns:
            A linked entry with opposite amounts.

        """
        date = _DATE.validate_python(date)
        with self._operation():
            return journals.reversal(self._session, entry_id, date=date, reversal_id=id, description=description)

    def post(
        self,
        *,
        id: UUID,  # ruff: ignore[builtin-argument-shadowing]
        date: DateInput,
        description: str,
        postings: Sequence[tuple[str, AmountInput]],
    ) -> models.Entry:
        """Post signed major units, rounding each line to cents before balancing.

        Returns:
            The posted entry or the original entry on an identical retry.

        """
        lines = tuple(starmap(schemas.Posting.from_amount, postings))
        journal = schemas.Journal(id=id, date=date, description=description, postings=lines)
        with self._operation():
            return journals.post(self._session, journal)

    def entry(self, entry_id: UUID) -> models.Entry | None:
        """Look up an event in the current ledger.

        Returns:
            The entry with this UUID, or None if it has not been posted.

        """
        self._require_transaction()
        return journals.find(self._session, entry_id)

    @overload
    def balance(self, account: str, *, start: DateInput | None = None, end: DateInput = date.max) -> Decimal: ...

    @overload
    def balance(
        self,
        account: None = None,
        *,
        start: DateInput | None = None,
        end: DateInput = date.max,
    ) -> tuple[schemas.Balance, ...]: ...

    def balance(
        self,
        account: str | None = None,
        *,
        start: DateInput | None = None,
        end: DateInput = date.max,
    ) -> Decimal | tuple[schemas.Balance, ...]:
        """Calculate balances over the inclusive date range.

        Returns:
            One account's net movement or the trial balance in account code order.
            All amounts use major units with two decimal places.

        """
        dates = _dates(start, end)
        self._require_transaction()
        if account is None:
            return balances.report(self._session, dates)
        code = ACCOUNT_CODE.validate_python(account)
        return major_units(balances.balance(self._session, code, dates))

    def journal(self, *, account: str | None = None, start: DateInput | None = None, end: DateInput = date.max) -> tuple[models.Entry, ...]:
        """Read journals within the inclusive date range.

        Returns:
            Complete entries in chronological order.

        """
        filters = _dates(start, end)
        if account is not None:
            code = ACCOUNT_CODE.validate_python(account)
            filters.append(col(models.Entry.postings).any(col(models.Posting.account) == code))
        self._require_transaction()
        return journals.read(self._session, filters)
