import asyncio
from datetime import date
from ezstorages import models
from ezstorages.asyncio import Accounting, database
from sqlalchemy.ext.asyncio import AsyncSession


async def main() -> None:
    """Record a refundable deposit in a host-owned transaction."""
    engine = database.create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)

        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, actor="user:42")
            await accounting.initialize(currency="EUR")
            bank = await accounting.create_account(code="bank", kind="cash")
            deposits = await accounting.create_account(
                code="deposits", kind="liability"
            )

            await accounting.transfer(
                debit=bank,
                credit=deposits,
                amount="75.00",
                date=date(2026, 1, 1),
                key="deposit:1",
                description="Refundable deposit",
            )
            balance = await accounting.balance(bank)
        print("Bank balance:", balance, "EUR")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
