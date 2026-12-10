from uuid import UUID
from decimal import Decimal
from datetime import date
from blackhole import Accounting, schemas
from sqlalchemy.ext.asyncio import AsyncSession


async def setup(session: AsyncSession) -> tuple[Accounting, dict[str, UUID]]:
    """Create an authorized ledger and two flat accounts."""
    config = schemas.LedgerConfig(name="Test", scope="organization:test", currency="USD")
    accounting = Accounting(session, config.id, actor="test:accountant", grants=frozenset({config.id}))
    await accounting.create_ledger(config)
    accounts = {}
    for name, kind in (("Cash", schemas.AccountType.ASSET), ("Sales", schemas.AccountType.REVENUE)):
        account = await accounting.create_account(schemas.AccountConfig(code=name, name=name, kind=kind))
        accounts[name] = account.id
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
