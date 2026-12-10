import pytest
from uuid import uuid4
from decimal import Decimal, localcontext
from datetime import date
from blackhole import schemas, exceptions
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from tests.scenarios import canonical
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.lists(st.integers(min_value=1, max_value=1_000_000), min_size=1, max_size=15))
async def test_posting_sequences_preserve_identities_and_reverse(engine: AsyncEngine, values: list[int]) -> None:
    """Preserve accounting identities, retries, and reversibility across generated sequences."""
    async with AsyncSession(engine) as session, session.begin():
        accounting, accounts = await canonical.setup(session)
        expected = Decimal(0)
        originals = []
        for value in values:
            amount = Decimal(value) / 100
            journal = schemas.Journal(
                date=date(2026, 1, 1),
                key=str(uuid4()),
                description="Generated revenue",
                postings=(
                    schemas.Posting(account_id=accounts["Cash"], amount=amount),
                    schemas.Posting(account_id=accounts["Sales"], amount=-amount),
                ),
            )
            entry = await accounting.post(journal)
            originals.append(entry)
            assert (await accounting.post(journal)).id == entry.id
            expected += amount
            filters = schemas.ReportFilter(end=date(2026, 12, 31))
            trial = await accounting.trial_balance(filters)
            assert trial.debit == trial.credit
            assert trial.difference == 0
            assert (await accounting.balance(accounts["Cash"], filters)).net == expected
            income = await accounting.income_statement(filters)
            sheet = await accounting.balance_sheet(filters, fiscal_start=date(2026, 1, 1))
            assert income.profit == expected
            assert sheet.assets == sheet.liabilities + sheet.equity == expected
            with pytest.raises(exceptions.AccountingError, match="fractional minor units"):
                await accounting.post(
                    journal.model_copy(
                        update={
                            "key": str(uuid4()),
                            "postings": (journal.postings[0], schemas.Posting(account_id=accounts["Sales"], amount="-0.001")),
                        }
                    )
                )
            assert (await accounting.balance(accounts["Cash"], filters)).net == expected
        for entry in originals:
            await accounting.reverse(entry.id, date=date(2026, 1, 2), key=str(uuid4()), description="Exact reversal")
        exported = await accounting.export()
        reconstructed = sum(
            posting.amount for entry in exported.entries for posting in entry.postings if posting.account_id == accounts["Cash"]
        )
        assert reconstructed == (await accounting.balance(accounts["Cash"], filters)).net == 0
        assert len(exported.entries) == len(values) * 2


@given(st.integers(min_value=0, max_value=9), st.integers(min_value=-9_000_000_000_000_000_000, max_value=9_000_000_000_000_000_000))
def test_exact_money_round_trip_under_low_context(scale: int, value: int) -> None:
    """Preserve every generated minor unit independently of ambient Decimal precision."""
    from blackhole import money

    with localcontext() as context:
        context.prec = 2
        assert money.units(money.amount(value, scale), scale) == value
