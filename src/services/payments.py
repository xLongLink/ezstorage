from sqlmodel import col, select, update
from sqlalchemy import func
from src.models.invoices import Invoice
from src.models.transactions import Transaction
from sqlmodel.ext.asyncio.session import AsyncSession


async def lock_invoice(database: AsyncSession, invoice_id: int) -> Invoice | None:
    """Serialize allocations on SQLite and PostgreSQL without changing invoice details."""

    result = await database.exec(
        update(Invoice)
        .where(col(Invoice.id) == invoice_id)
        .values(id=invoice_id)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        return None
    invoice = await database.get(Invoice, invoice_id)
    return invoice


async def outstanding_cents(database: AsyncSession, invoice: Invoice) -> int:
    """Calculate the unpaid remainder from non-voided linked receipts."""

    result = await database.exec(
        select(func.coalesce(func.sum(col(Transaction.amount_cents)), 0)).where(
            Transaction.invoice_id == invoice.id, col(Transaction.voided_at).is_(None)
        )
    )
    paid = result.one()
    return invoice.amount_cents - int(paid)
