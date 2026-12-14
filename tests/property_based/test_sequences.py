import pytest
from tests import helpers
from datetime import date
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


@pytest.mark.parametrize("values", [[1], [99, 1, 99, 1_000_000], [1] * 15])
async def test_posting_sequences_preserve_identities_and_corrections(engine: AsyncEngine, values: list[int]) -> None:
    """Preserve accounting identities and retries across sales and corrections."""
    async with AsyncSession(engine) as session:
        await session.begin()
        accounting = Accounting(session)
        expected = 0
        originals = []
        for amount in values:
            journal = helpers.sale(key=f"sale:{len(originals)}", amount=amount)
            entry = await accounting.post(journal)
            originals.append(entry)
            assert (await accounting.post(journal)).id == entry.id
            expected += amount
            trial = await accounting.trial_balance()
            assert sum(row.debit for row in trial) == sum(row.credit for row in trial) == expected
            assert next(row.net for row in trial if row.account == "Cash") == expected
        for entry in originals:
            await accounting.reverse(entry.id, key=f"correct:{entry.key}", date=date(2026, 1, 2), description="Correct sale")
        entries = await accounting.journal()
        reconstructed = sum(posting.amount for entry in entries for posting in entry.postings if posting.account == "Cash")
        assert reconstructed == 0
        assert all(row.net == 0 for row in await accounting.trial_balance())
        assert len(entries) == len(values) * 2
