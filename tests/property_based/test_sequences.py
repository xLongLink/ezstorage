from tests import helpers
from decimal import Decimal, localcontext
from datetime import date
from blackhole import schemas
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.lists(st.integers(min_value=1, max_value=1_000_000), min_size=1, max_size=15))
async def test_posting_sequences_preserve_identities_and_reverse(engine: AsyncEngine, values: list[int]) -> None:
    """Preserve accounting identities, retries, and reversibility across generated sequences."""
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
            assert trial.debit == trial.credit
            assert trial.difference == 0
            assert next(row.net for row in trial.rows if row.account.id == accounts["Cash"]) == expected
            assert trial.debit == expected
        for entry in originals:
            await accounting.reverse(entry.id, date=date(2026, 1, 2), key=f"reverse:{entry.key}", description="Exact reversal")
        entries = await accounting.journal(filters)
        reconstructed = sum(posting.amount for entry in entries for posting in entry.postings if posting.account_id == accounts["Cash"])
        assert reconstructed == 0
        assert all(row.net == 0 for row in (await accounting.trial_balance(filters)).rows)
        assert len(entries) == len(values) * 2


@given(st.integers(min_value=0, max_value=9), st.integers(min_value=-9_000_000_000_000_000_000, max_value=9_000_000_000_000_000_000))
def test_exact_money_round_trip_under_low_context(scale: int, value: int) -> None:
    """Preserve every generated minor unit independently of ambient Decimal precision."""
    from blackhole import money

    with localcontext() as context:
        context.prec = 2
        assert money.units(money.amount(value, scale), scale) == value
