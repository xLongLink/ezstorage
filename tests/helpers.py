from decimal import Decimal
from datetime import date
from ezstorages import schemas
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession


async def setup(session: AsyncSession) -> Accounting:
    """Initialize the test ledger.

    Returns:
        The bound accounting service.

    """
    accounting = Accounting(session, actor="test:accountant")
    await accounting.initialize()
    return accounting


def sale(key: str = "sale", amount: Decimal | str = "10.01") -> schemas.Journal:
    """Describe a cash sale shared by posting and transaction tests.

    Returns:
        A journal debiting Cash and crediting Sales.

    """
    return schemas.Journal(
        key=key,
        date=date(2026, 1, 1),
        description="Sale",
        postings=(
            schemas.Posting(account="Cash", amount=amount),
            schemas.Posting(account="Sales", amount=Decimal(amount).copy_negate()),
        ),
    )
