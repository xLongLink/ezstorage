from uuid import UUID, uuid4
from decimal import Decimal
from datetime import date
from ezstorage import Accounting, schemas
from sqlalchemy.ext.asyncio import AsyncSession


async def setup(session: AsyncSession) -> tuple[Accounting, dict[str, UUID]]:
    """Create a ledger and two flat accounts."""
    ledger_id = uuid4()
    accounting = Accounting(session, ledger_id, actor="test:accountant")
    await accounting.create_ledger()
    accounts = {}
    for code in ("Cash", "Sales"):
        account = await accounting.create_account(schemas.AccountConfig(code=code))
        accounts[code] = account.id
    return accounting, accounts


def sale(accounts: dict[str, UUID], key: str = "sale", amount: Decimal | str = "10.01") -> schemas.Journal:
    """Describe a cash sale shared by posting and transaction tests."""
    return schemas.Journal(
        key=key,
        date=date(2026, 1, 1),
        description="Sale",
        postings=(
            schemas.Posting(account_id=accounts["Cash"], amount=amount),
            schemas.Posting(account_id=accounts["Sales"], amount=Decimal(amount).copy_negate()),
        ),
    )
