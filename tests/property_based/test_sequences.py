import pytest
from uuid import uuid4
from tests import helpers
from decimal import Decimal
from datetime import date
from ezstorages.asyncio import Ledger
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


@pytest.mark.parametrize("values", [[1], [99, 1, 99, 1_000_000], [1] * 15])
async def test_posting_sequences_preserve_identities_and_corrections(engine: AsyncEngine, values: list[int]) -> None:
    """Preserve accounting identities and retries across sales and corrections."""
    async with AsyncSession(engine) as session:
        await session.begin()
        ledger = Ledger(session)
        expected = Decimal(0)
        originals = []
        for amount in values:
            journal = helpers.sale(amount=amount)
            entry = await ledger.post(**journal)
            originals.append(entry)
            assert (await ledger.post(**journal)).id == entry.id
            expected += Decimal(amount) / 100
            trial = await ledger.balance()
            assert sum(row.debit for row in trial) == sum(row.credit for row in trial) == expected
            assert next(row.net for row in trial if row.account == "Cash") == expected
        for entry in originals:
            await ledger.reverse(entry.id, id=uuid4(), date=date(2026, 1, 2), description="Correct sale")
        entries = await ledger.journal()
        reconstructed = sum(posting.amount for entry in entries for posting in entry.postings if posting.account == "Cash")
        assert reconstructed == 0
        assert all(row.net == 0 for row in await ledger.balance())
        assert len(entries) == len(values) * 2
