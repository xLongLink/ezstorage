from uuid import UUID, uuid4
from typing import Self, overload
from decimal import Decimal
from datetime import date
from sqlmodel import SQLModel
from threading import Lock
from contextlib import contextmanager
from ezstorages import sync, models, sqlite, schemas, expressions
from sqlalchemy import inspect, create_engine
from dataclasses import dataclass
from sqlalchemy.orm import Session
from collections.abc import Sequence, Generator
from sqlalchemy.pool import StaticPool
from ezstorages.types import ACCOUNT_CODE, DateInput, AmountInput
from sqlalchemy.engine import make_url


@dataclass(frozen=True, slots=True)
class Account(expressions.Account["Ledger"]):
    """Reference one account in a standalone ledger."""

    def __str__(self) -> str:
        """Read the balance when displaying the account.

        Returns:
            The account code and current balance in major units.

        """
        return f"Account(code={self.code!r}, balance={self.balance()})"

    def balance(self, *, start: DateInput | None = None, end: DateInput = date.max) -> Decimal:
        """Calculate movement over the inclusive date range.

        Returns:
            Debits minus credits in major units with two decimal places.

        """
        return self.ledger.balance(self.code, start=start, end=end)

    def journal(self, *, start: DateInput | None = None, end: DateInput = date.max) -> tuple[models.Entry, ...]:
        """Read this account's journal.

        Returns:
            Complete entries involving this account, in chronological order.

        """
        return self.ledger.journal(account=self.code, start=start, end=end)


class Ledger:
    """Manage a standalone ledger with one transaction per call."""

    def __init__(self, database_url: str = "sqlite://") -> None:
        """Initialize new books or open an existing complete set of accounting tables."""
        self._lock = Lock()
        self._closed = False
        url = make_url(database_url)
        backend = url.get_backend_name()
        sync.require_backend(backend)
        if backend == "sqlite":
            self._engine = create_engine(url, poolclass=StaticPool, connect_args={"check_same_thread": False})
            sqlite.configure(self._engine)
        else:
            self._engine = create_engine(url)
        try:
            self._initialize()
        except Exception:
            self._engine.dispose()
            raise

    def _initialize(self) -> None:
        tables = [inspect(model).local_table for model in (models.Entry, models.Posting, models.ClosedPeriod)]
        with self._engine.begin() as connection:
            expected = {table.name for table in tables}
            present = expected.intersection(inspect(connection).get_table_names())
            if not present:
                SQLModel.metadata.create_all(connection, tables=tables)
            elif present != expected:
                msg = f"Incomplete accounting schema; missing: {', '.join(sorted(expected - present))}"
                raise ValueError(msg)

    def __repr__(self) -> str:
        """Summarize the ledger without querying the database.

        Returns:
            The database type and a flag for closed ledgers.

        """
        state = ", closed=True" if self._closed else ""
        return f"Ledger(database={self._engine.dialect.name!r}{state})"

    @contextmanager
    def _transaction(self) -> Generator[sync.Ledger]:
        with self._lock:
            if self._closed:
                msg = "Ledger is closed"
                raise RuntimeError(msg)
            with Session(self._engine) as session, session.begin():
                yield sync.Ledger(session)

    def close(self) -> None:
        """Release database connections and discard any in-memory data."""
        with self._lock:
            if not self._closed:
                self._engine.dispose()
                self._closed = True

    def __getitem__(self, account: str) -> Account:
        """Select an account by code.

        Returns:
            A reference that creates no database records.

        """
        return Account(self, ACCOUNT_CODE.validate_python(account))

    def __iadd__(self, transaction: expressions.Transaction) -> Self:
        """Record an expression.

        Returns:
            This ledger for subsequent operations.

        """
        self.record(transaction)
        return self

    def record(
        self,
        transaction: expressions.Transaction,
        *,
        description: str = "",
        date: DateInput | None = None,
        id: UUID | None = None,  # ruff: ignore[builtin-argument-shadowing]
    ) -> models.Entry:
        """Record a transaction expression.

        Returns:
            The entry with the supplied or generated event ID.

        """
        return self.post(id=id, date=transaction.date_for(self, date), description=description, postings=transaction.postings)

    def post(
        self,
        *,
        date: DateInput,
        description: str,
        postings: Sequence[tuple[str, AmountInput]],
        id: UUID | None = None,  # ruff: ignore[builtin-argument-shadowing]
    ) -> models.Entry:
        """Post signed major units, rounding each line to cents before balancing.

        Returns:
            The balanced entry with the supplied or generated event ID.

        """
        with self._transaction() as ledger:
            return ledger.post(date=date, description=description, postings=postings, id=uuid4() if id is None else id)

    def reverse(self, entry_id: UUID, *, date: DateInput, description: str, id: UUID | None = None) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Reverse an existing entry.

        Returns:
            The offsetting entry with the supplied or generated event ID.

        """
        with self._transaction() as ledger:
            return ledger.reverse(entry_id, date=date, description=description, id=uuid4() if id is None else id)

    def close_period(self, start: DateInput, end: DateInput) -> models.ClosedPeriod:
        """Block new entries in the inclusive date range.

        Returns:
            The new or existing closed period.

        """
        with self._transaction() as ledger:
            return ledger.close_period(start, end)

    def closed_periods(self) -> tuple[models.ClosedPeriod, ...]:
        """List closed periods.

        Returns:
            Periods ordered by start date.

        """
        with self._transaction() as ledger:
            return ledger.closed_periods()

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
        with self._transaction() as ledger:
            return ledger.balance(account, start=start, end=end)

    def entry(self, entry_id: UUID) -> models.Entry | None:
        """Look up an event.

        Returns:
            The entry or None if the event has not been posted.

        """
        with self._transaction() as ledger:
            return ledger.entry(entry_id)

    def journal(self, *, account: str | None = None, start: DateInput | None = None, end: DateInput = date.max) -> tuple[models.Entry, ...]:
        """Read entries by date and optional account.

        Returns:
            Complete entries in chronological order.

        """
        with self._transaction() as ledger:
            return ledger.journal(account=account, start=start, end=end)
