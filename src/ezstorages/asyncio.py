from typing import Concatenate, overload
from decimal import Decimal
from datetime import date
from functools import wraps
from ezstorages import engine, schemas, expressions
from collections.abc import Callable, Awaitable
from ezstorages.types import DateInput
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

    @overload
    async def balance(self, account: str, *, start: DateInput | None = None, end: DateInput = date.max) -> Decimal: ...

    @overload
    async def balance(
        self,
        account: None = None,
        *,
        start: DateInput | None = None,
        end: DateInput = date.max,
    ) -> tuple[schemas.Balance, ...]: ...

    async def balance(
        self,
        account: str | None = None,
        *,
        start: DateInput | None = None,
        end: DateInput = date.max,
    ) -> Decimal | tuple[schemas.Balance, ...]:
        """Calculate balances over the inclusive date range.

        Returns:
            One account's net movement or the trial balance in account code order.

        """
        return await self._session.run_sync(lambda _: self._ledger.balance(account, start=start, end=end))

    record = _async(engine.Ledger.record)
    close_period = _async(engine.Ledger.close_period)
    closed_periods = _async(engine.Ledger.closed_periods)
    reverse = _async(engine.Ledger.reverse)
    post = _async(engine.Ledger.post)
    entry = _async(engine.Ledger.entry)
    journal = _async(engine.Ledger.journal)
