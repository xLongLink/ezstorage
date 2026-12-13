import asyncer
from uuid import UUID
from ezstorages import engine, models, database
from collections.abc import Callable
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession


class Accounting:
    """Blocking ledger operations for the duration of a synchronous callback."""

    def __init__(self, accounting: engine.Accounting) -> None:
        """Route each call back to the session's event loop."""
        self._accounting = accounting
        self.create_ledger = asyncer.syncify(accounting.create_ledger)
        self.create_account = asyncer.syncify(accounting.create_account)
        self.chart = asyncer.syncify(accounting.chart)
        self.close_period = asyncer.syncify(accounting.close_period)
        self.closed_periods = asyncer.syncify(accounting.closed_periods)
        self.transfer = asyncer.syncify(accounting.transfer)
        self.reverse = asyncer.syncify(accounting.reverse)
        self.post = asyncer.syncify(accounting.post)
        self.balance = asyncer.syncify(accounting.balance)
        self.journal = asyncer.syncify(accounting.journal)
        self.trial_balance = asyncer.syncify(accounting.trial_balance)

    @property
    def ledger_id(self) -> UUID:
        """The ledger selected by the host."""
        return self._accounting.ledger_id


async def apply[T](accounting: engine.Accounting, operation: Callable[[Accounting], T]) -> T:
    """Run blocking code in a worker using the host's active transaction.

    Returns:
        The callback result, leaving the transaction open.

    """
    return await asyncer.asyncify(operation)(Accounting(accounting))


@asyncer.runnify
async def run[T](url: str | URL, ledger_id: UUID, operation: Callable[[Accounting], T], *, actor: str, create_tables: bool = False) -> T:
    """Run one transaction from a synchronous program, rolling back on failure.

    Returns:
        The callback result after commit.

    """
    db = database.create_engine(url)
    try:
        if create_tables:
            async with db.begin() as connection:
                await connection.run_sync(models.Base.metadata.create_all)
        async with AsyncSession(db) as session, session.begin():
            accounting = engine.Accounting(session, ledger_id, actor=actor)
            return await apply(accounting, operation)
    finally:
        await db.dispose()
