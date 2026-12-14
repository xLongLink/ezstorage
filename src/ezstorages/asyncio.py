from typing import Concatenate
from functools import wraps
from ezstorages import engine, expressions
from collections.abc import Callable, Awaitable
from sqlalchemy.ext.asyncio import AsyncSession

__all__ = ["Ledger"]


def _async[**P, T](operation: Callable[Concatenate[engine.Ledger, P], T]) -> Callable[Concatenate["Ledger", P], Awaitable[T]]:
    @wraps(operation)
    async def call(self: "Ledger", *args: P.args, **kwargs: P.kwargs) -> T:
        return await self._session.run_sync(lambda _session: operation(self._ledger, *args, **kwargs))

    return call


class Ledger:
    """Operate on the database's books inside a caller-owned async transaction."""

    def __init__(self, session: AsyncSession) -> None:
        """Bind a caller-owned async session."""
        self._session = session
        self._ledger = engine.Ledger(session.sync_session)

    def __getitem__(self, account: str) -> expressions.Account[engine.Ledger]:
        """Select an account by code.

        Returns:
            An account reference without accessing the database.

        """
        return self._ledger[account]

    record = _async(engine.Ledger.record)
    close_period = _async(engine.Ledger.close_period)
    closed_periods = _async(engine.Ledger.closed_periods)
    reverse = _async(engine.Ledger.reverse)
    post = _async(engine.Ledger.post)
    balance = _async(engine.Ledger.balance)
    entry = _async(engine.Ledger.entry)
    journal = _async(engine.Ledger.journal)
    trial_balance = _async(engine.Ledger.trial_balance)
