from uuid import UUID
from datetime import date
from blackhole import models, schemas, database, reporting, exceptions
from blackhole.services import catalog, posting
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
        """Add an account; structure and classification are thereafter fixed."""
        async with self._database.write():
            return await catalog.create_account(self._database, config)

    async def set_account_active(self, account_id: UUID, *, active: bool) -> None:
        """Enable or disable future postings without altering account history."""
        async with self._database.write():
            await catalog.set_account_active(self._database, account_id, active=active)

    async def create_period(self, config: schemas.PeriodConfig) -> schemas.Period:
        """Create a non-overlapping inclusive accounting period."""
        async with self._database.write():
            return await catalog.create_period(self._database, config)

    async def close_period(self, period_id: UUID) -> schemas.Period:
        """Permanently lock a period; no implicit closing journals are created."""
        async with self._database.write():
            return await catalog.close_period(self._database, period_id)

    async def post(self, journal: schemas.Journal) -> schemas.Entry:
        """Append a balanced entry, or return an identical idempotent submission."""
        async with self._database.write() as ledger:
            return await posting.post(self._database, ledger.scale, journal)

    async def reverse(self, entry_id: UUID, *, date: date, key: str, description: str) -> schemas.Entry:
        """Append an exact reversal in an open period, preserving dimensions."""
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
        """Return direct account movements; totals never double-count hierarchy rows."""
        snapshot = await self._snapshot()
        return snapshot.trial_balance(filters)

    async def balance(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.Balance:
        """Return an account balance, including descendants by default."""
        snapshot = await self._snapshot()
        return snapshot.balance(account_id, filters)

    async def income_statement(self, filters: schemas.ReportFilter) -> schemas.IncomeStatement:
        """Report revenue less expenses over inclusive accounting dates."""
        snapshot = await self._snapshot()
        return snapshot.income_statement(filters)

    async def balance_sheet(self, filters: schemas.ReportFilter, *, fiscal_start: date) -> schemas.BalanceSheet:
        """Include cumulative unclosed earnings in equity, without closing journals."""
        snapshot = await self._snapshot()
        return snapshot.balance_sheet(filters, fiscal_start=fiscal_start)

    async def general_ledger(self, account_id: UUID, filters: schemas.ReportFilter) -> schemas.GeneralLedger:
        """Return opening and closing net balances with full matching journals."""
        snapshot = await self._snapshot()
        return snapshot.general_ledger(account_id, filters)

    async def export(self) -> schemas.Export:
        """Return all records in stable order; serialize with model_dump_json()."""
        ledger = await self._database.ledger()
        return schemas.Export(
            ledger=schemas.LedgerConfig.model_validate(ledger),
            accounts=await self._database.accounts(),
            periods=await self._database.periods(),
            entries=await self._database.entries(ledger.scale),
        )
