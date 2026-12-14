from uuid import UUID, uuid4
from datetime import date
from pydantic import TypeAdapter
from sqlmodel import SQLModel
from threading import Lock
from contextlib import contextmanager
from ezstorages import sync, models, sqlite, schemas
from sqlalchemy import inspect, create_engine
from dataclasses import dataclass
from sqlalchemy.orm import Session
from collections.abc import Sequence, Generator
from sqlalchemy.pool import StaticPool
from ezstorages.types import Money, AccountCode
from sqlalchemy.engine import make_url


@dataclass(frozen=True, slots=True)
class Account:
    """Reference one account in a standalone ledger."""

    ledger: "Ledger"
    code: AccountCode

    def debit(self, *, credit: str, amount: Money, description: str, date: date | None = None, id: UUID | None = None) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Debit this account.

        Returns:
            The entry crediting the named counterpart.

        """
        return self.ledger.transfer(debit=self.code, credit=credit, amount=amount, description=description, date=date, id=id)

    def credit(self, *, debit: str, amount: Money, description: str, date: date | None = None, id: UUID | None = None) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Credit this account.

        Returns:
            The entry debiting the named counterpart.

        """
        return self.ledger.transfer(debit=debit, credit=self.code, amount=amount, description=description, date=date, id=id)

    def balance(self, *, start: date | None = None, end: date = date.max) -> int:
        """Calculate movement over the inclusive date range.

        Returns:
            Debits minus credits in minor units.

        """
        return self.ledger.balance(self.code, start=start, end=end)

    def journal(self, *, start: date | None = None, end: date = date.max) -> tuple[models.Entry, ...]:
        """Read this account's journal.

        Returns:
            Complete entries involving this account, in chronological order.

        """
        return self.ledger.journal(account=self.code, start=start, end=end)


_ACCOUNT = TypeAdapter(AccountCode)


class Ledger:
    """Manage a standalone ledger with one transaction per call."""

    def __init__(self, database_url: str = "sqlite://") -> None:
        """Open a database and create missing accounting tables."""
        self._lock = Lock()
        self._closed = False
        url = make_url(database_url)
        if url.get_backend_name() == "sqlite":
            self._engine = create_engine(url, poolclass=StaticPool, connect_args={"check_same_thread": False})
            sqlite.configure(self._engine)
        else:
            self._engine = create_engine(url)
        tables = [inspect(model).local_table for model in (models.Entry, models.Posting, models.ClosedPeriod)]
        SQLModel.metadata.create_all(self._engine, tables=tables)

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
        return Account(self, _ACCOUNT.validate_python(account))

    def transfer(  # ruff: ignore[too-many-arguments]
        self,
        *,
        debit: str,
        credit: str,
        amount: Money,
        description: str,
        date: date | None = None,
        id: UUID | None = None,  # ruff: ignore[builtin-argument-shadowing]
    ) -> models.Entry:
        """Transfer a positive amount between two accounts.

        Returns:
            The entry with the supplied or generated event ID.

        """
        event_id = uuid4() if id is None else id
        with self._transaction() as ledger:
            return ledger.transfer(debit=debit, credit=credit, amount=amount, description=description, date=date, id=event_id)

    def post(self, *, date: date, description: str, postings: Sequence[tuple[str, Money]], id: UUID | None = None) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Post signed amounts in the supplied order.

        Returns:
            The balanced entry with the supplied or generated event ID.

        """
        with self._transaction() as ledger:
            return ledger.post(date=date, description=description, postings=postings, id=uuid4() if id is None else id)

    def reverse(self, entry_id: UUID, *, date: date, description: str, id: UUID | None = None) -> models.Entry:  # ruff: ignore[builtin-argument-shadowing]
        """Reverse an existing entry.

        Returns:
            The offsetting entry with the supplied or generated event ID.

        """
        with self._transaction() as ledger:
            return ledger.reverse(entry_id, date=date, description=description, id=uuid4() if id is None else id)

    def close_period(self, start: date, end: date) -> models.ClosedPeriod:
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

    def balance(self, account: str, *, start: date | None = None, end: date = date.max) -> int:
        """Calculate account movement.

        Returns:
            Debits minus credits in minor units.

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

    def journal(self, *, account: str | None = None, start: date | None = None, end: date = date.max) -> tuple[models.Entry, ...]:
        """Read entries by date and optional account.

        Returns:
            Complete entries in chronological order.

        """
        with self._transaction() as ledger:
            return ledger.journal(account=account, start=start, end=end)

    def trial_balance(self, *, start: date | None = None, end: date = date.max) -> tuple[schemas.Balance, ...]:
        """Aggregate postings by account.

        Returns:
            Debit, credit and net totals in account order.

        """
        with self._transaction() as ledger:
            return ledger.trial_balance(start=start, end=end)
