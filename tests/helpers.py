from uuid import UUID
from decimal import Decimal
from datetime import date
from ezstorages import schemas
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession


async def setup(session: AsyncSession) -> tuple[Accounting, dict[str, UUID]]:
    """Create a ledger and two flat accounts.

    Returns:
        The bound accounting service and account IDs keyed by code.

    """
    accounting = Accounting(session, actor="test:accountant")
    await accounting.initialize()
    accounts = {}
    for code in ("Cash", "Sales"):
        account = await accounting.create_account(code=code)
        accounts[code] = account.id
    return accounting, accounts


def sale(accounts: dict[str, UUID], key: str = "sale", amount: Decimal | str = "10.01") -> schemas.Journal:
    """Describe a cash sale shared by posting and transaction tests.

    Returns:
        A journal debiting Cash and crediting Sales.

    """
    return schemas.Journal(
        key=key,
        date=date(2026, 1, 1),
        description="Sale",
        postings=(
            schemas.Posting(account_id=accounts["Cash"], amount=amount),
            schemas.Posting(account_id=accounts["Sales"], amount=Decimal(amount).copy_negate()),
        ),
    )
