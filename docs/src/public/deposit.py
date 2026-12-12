import asyncio
from uuid import uuid4
from datetime import date
from ezstorages import Accounting, models, database
from sqlalchemy.ext.asyncio import AsyncSession


async def main() -> None:
    """Record one deposit in a temporary SQLite ledger."""
    engine = database.create_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)

        async with AsyncSession(engine) as session, session.begin():
            accounting = Accounting(session, uuid4(), actor="owner")
            await accounting.create_ledger(currency="CHF")
            bank = await accounting.create_account(
                code="1000",
                name="Bank",
                kind="cash",
            )
            capital = await accounting.create_account(
                code="3000",
                name="Capital",
                kind="equity",
            )

            # region transfer
            await accounting.transfer(
                debit=bank,
                credit=capital,
                amount="1000.00",
                date=date(2026, 1, 1),
                key="deposit:1",
                description="Owner deposit",
            )
            # endregion
            print("Bank balance:", await accounting.balance(bank), "CHF")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
