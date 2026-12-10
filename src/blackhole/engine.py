from uuid import UUID
from typing import cast
from datetime import date
from blackhole import models, schemas, database, reporting, exceptions
from sqlalchemy import update
from sqlalchemy.engine import CursorResult
from blackhole.services import posting
from sqlalchemy.ext.asyncio import AsyncSession


class Accounting:
    """Operate on one authorized ledger inside a caller-owned transaction."""

    def __init__(self, session: AsyncSession, ledger_id: UUID, *, actor: str, grants: frozenset[UUID]) -> None:
        """Bind an authorized ledger to the host's asynchronous session."""
        self._database = database.LedgerSession(session, ledger_id, actor=actor, grants=grants)

    @property
    def ledger_id(self) -> UUID:
        """The accounting scope selected for this service."""
        return self._database.ledger_id

    async def create_ledger(self, config: schemas.LedgerConfig) -> schemas.LedgerConfig:
        """Create the ledger identified by this service's trusted grant."""
        async with self._database.operation():
            if config.id != self.ledger_id:
                raise exceptions.AccessError("Configuration does not match the granted ledger")
            self._database.session.add(models.Ledger(**config.model_dump()))
        return config

    async def create_account(self, config: schemas.AccountConfig) -> schemas.Account:
        """Add an account with a fixed code and classification."""
        async with self._database.write():
            account = models.Account(ledger_id=self.ledger_id, active=True, **config.model_dump())
            self._database.session.add(account)
            return schemas.Account.model_validate(account)

    async def set_account_active(self, account_id: UUID, *, active: bool) -> None:
        """Enable or disable future postings without altering account history."""
        async with self._database.write():
            result = await self._database.session.execute(
                update(models.Account)
                .where(models.Account.ledger_id == self.ledger_id, models.Account.id == account_id)
                .values(active=active)
                .execution_options(synchronize_session="fetch")
            )
            if cast(CursorResult, result).rowcount == 0:
                raise exceptions.AccountingError("Account not found")

    async def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced entry, or return an identical idempotent submission."""
        async with self._database.write() as ledger:
            return await posting.post(self._database, ledger.scale, journal)

    async def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Append an exact linked reversal without changing the original entry."""
        async with self._database.write() as ledger:
            return await posting.reverse(self._database, ledger.scale, entry_id, date=date, key=key, description=description)

    async def _snapshot(self) -> reporting.Snapshot:
        # The ledger lock keeps these reads consistent with every supported writer.
        ledger = await self._database.ledger()
        return reporting.Snapshot(
            scale=ledger.scale,
            accounts={account.id: account for account in await self._database.accounts()},
            entries=await self._database.entries(ledger.scale),
        )

    async def journal(self, filters: schemas.ReportFilter) -> tuple[schemas.Entry, ...]:
        """Return whole entries with at least one matching line, never partial journals."""
        snapshot = await self._snapshot()
        return snapshot.journal(filters)

    async def trial_balance(self, filters: schemas.ReportFilter) -> schemas.TrialBalance:
        """Return direct account movements and balanced ledger totals."""
        snapshot = await self._snapshot()
        return snapshot.trial_balance(filters)

    async def balance(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.Balance:
        """Return the selected account's balance over inclusive dates."""
        snapshot = await self._snapshot()
        return snapshot.balance(account_id, filters)
