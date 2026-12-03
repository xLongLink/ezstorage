from sqlmodel import col, select, update
from sqlalchemy import func
from src.models.bills import Bill
from src.models.transactions import Transaction
from sqlmodel.ext.asyncio.session import AsyncSession


async def lock_bill(database: AsyncSession, bill_id: int) -> Bill | None:
    """Serialize payment allocations on SQLite and PostgreSQL."""

    result = await database.exec(
        update(Bill)
        .where(col(Bill.id) == bill_id)
        .values(id=bill_id)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        return None
    bill = await database.get(Bill, bill_id)
    return bill


async def outstanding_cents(database: AsyncSession, bill: Bill) -> int:
    """Calculate the unpaid remainder from active outgoing payments."""

    result = await database.exec(
        select(func.coalesce(func.sum(col(Transaction.amount_cents)), 0)).where(
            Transaction.bill_id == bill.id,
            Transaction.direction == "out",
            col(Transaction.voided_at).is_(None),
        )
    )
    paid = result.one()
    return bill.amount_cents - int(paid)
