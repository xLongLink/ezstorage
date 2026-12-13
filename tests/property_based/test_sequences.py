import pytest
from tests import helpers
from decimal import Decimal, localcontext
from datetime import date
from ezstorages import money, schemas, calculations
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


@pytest.mark.parametrize("values", [[1], [99, 1, 99, 1_000_000], [1] * 15])
async def test_posting_sequences_preserve_identities_and_corrections(engine: AsyncEngine, values: list[int]) -> None:
    """Preserve accounting identities and retries across sales and corrections."""
    async with AsyncSession(engine) as session:
        await session.begin()
        accounting, accounts = await helpers.setup(session)
        filters = schemas.ReportFilter(end=date(2026, 12, 31))
        expected = Decimal(0)
        originals = []
        for value in values:
            amount = Decimal(value) / 100
            journal = helpers.sale(accounts, key=f"sale:{len(originals)}", amount=amount)
            entry = await accounting.post(journal)
            originals.append(entry)
            assert (await accounting.post(journal)).id == entry.id
            expected += amount
            trial = await accounting.trial_balance(filters)
            assert sum(row.debit for row in trial) == sum(row.credit for row in trial) == expected
            assert next(row.net for row in trial if row.account.id == accounts["Cash"]) == expected
        for entry in originals:
            await accounting.reverse(entry.id, key=f"correct:{entry.key}", date=date(2026, 1, 2), description="Correct sale")
        entries = await accounting.journal(filters)
        reconstructed = sum(posting.amount for entry in entries for posting in entry.postings if posting.account_id == accounts["Cash"])
        assert reconstructed == 0
        assert all(row.net == 0 for row in await accounting.trial_balance(filters))
        assert len(entries) == len(values) * 2


@pytest.mark.parametrize("value", [-9 * 10**18, -12345, -1, 0, 1, 12345, 9 * 10**18 - 1, 9 * 10**18])
def test_exact_money_round_trip_under_low_context(value: int) -> None:
    """Preserve minor units independently of ambient Decimal precision."""
    with localcontext() as context:
        context.prec = 2
        assert money.units(money.amount(value)) == value


@pytest.mark.parametrize(("cents", "periods"), [(0, 1), (1, 120), (3, 5), (100, 3), (10**12, 120)])
def test_depreciation_never_exceeds_cost(cents: int, periods: int) -> None:
    """Conserve every cent even when regular rounding would exhaust an asset early."""
    cost = Decimal(cents) / 100
    charges = calculations.straight_line_depreciation(cost, 0, periods)
    assert len(charges) == periods
    assert min(charges) >= 0
    assert sum(charges) == cost
