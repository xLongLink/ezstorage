from typing import Concatenate
from functools import wraps
from ezstorages import engine, database
from collections.abc import Callable, Awaitable
from sqlalchemy.ext.asyncio import AsyncSession

__all__ = ["Accounting", "database"]


def _async[**P, T](operation: Callable[Concatenate[engine.Accounting, P], T]) -> Callable[Concatenate["Accounting", P], Awaitable[T]]:
    @wraps(operation)
    async def call(self: "Accounting", *args: P.args, **kwargs: P.kwargs) -> T:
        return await self._session.run_sync(lambda _session: operation(self._accounting, *args, **kwargs))

    return call


class Accounting:
    """Operate on the database's books inside a caller-owned async transaction."""

    def __init__(self, session: AsyncSession, *, actor: str) -> None:
        """Bind the actor to a caller-owned async session."""
        self._session = session
        self._accounting = engine.Accounting(session.sync_session, actor=actor)

    initialize = _async(engine.Accounting.initialize)
    create_account = _async(engine.Accounting.create_account)
    chart = _async(engine.Accounting.chart)
    close_period = _async(engine.Accounting.close_period)
    closed_periods = _async(engine.Accounting.closed_periods)
    transfer = _async(engine.Accounting.transfer)
    reverse = _async(engine.Accounting.reverse)
    post = _async(engine.Accounting.post)
    balance = _async(engine.Accounting.balance)
    journal = _async(engine.Accounting.journal)
    trial_balance = _async(engine.Accounting.trial_balance)
