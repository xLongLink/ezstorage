import pytest
from uuid import uuid4
from datetime import date
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession

JAN = date(2026, 1, 1)
FEB = date(2026, 2, 1)


async def test_taxable_sale_trial_balance(session: AsyncSession) -> None:
    """Reconcile a tax-inclusive receipt without counting tax as revenue."""
    books = Accounting(session)
    assert await books.trial_balance() == ()
    bank = "till"
    vat = "tax-due"
    sales = "meals"
    await books.post(
        date=JAN,
        id=uuid4(),
        description="Cash sale",
        postings=(
            (bank, 10_810),
            (sales, -10_000),
            (vat, -810),
        ),
    )
    balances = await books.trial_balance()
    assert {row.account: row.net for row in balances} == {
        bank: 10_810,
        sales: -10_000,
        vat: -810,
    }


async def test_close_retry_and_correct(session: AsyncSession) -> None:
    """Preserve the closed month and offset an error in the next one."""
    books = Accounting(session)
    rent = "6000"
    bank = "1000"
    amount = 15_001
    rent_id, undo_id = uuid4(), uuid4()
    assert await books.entry(rent_id) is None
    original = await books.transfer(date=JAN, id=rent_id, debit=rent, credit=bank, amount=amount, description="January rent")
    close = await books.close_period(JAN, date(2026, 1, 31))
    assert await books.closed_periods() == (close,)
    assert await books.close_period(close.start, close.end) == close
    with pytest.raises(ValueError, match="overlap"):
        await books.close_period(close.end, FEB)
    assert await books.transfer(date=JAN, id=rent_id, debit=rent, credit=bank, amount=amount, description="January rent") == original
    with pytest.raises(ValueError, match="closed"):
        await books.reverse(original.id, date=close.end, id=undo_id, description="Duplicate invoice")
    reversal = await books.reverse(original.id, date=FEB, id=undo_id, description="Duplicate invoice")
    assert reversal.reversal_of == rent_id
    assert await books.entry(undo_id) == reversal
    with pytest.raises(ValueError, match="Entry ID"):
        await books.post(id=undo_id, date=FEB, description="Duplicate invoice", postings=[(rent, -amount), (bank, amount)])
    assert await books.reverse(original.id, date=FEB, id=undo_id, description="Duplicate invoice") == reversal
    with pytest.raises(ValueError, match="already reversed"):
        await books.reverse(original.id, date=FEB, id=uuid4(), description="Duplicate invoice")
    assert await books.journal() == (original, reversal)
    assert await books.balance(bank, end=close.end) == -amount
    assert await books.balance(bank) == 0


async def test_compound_reversal(session: AsyncSession) -> None:
    """Offset repeated postings without changing the original journal."""
    books = Accounting(session)
    expense = "6100"
    bank = "1000"
    entry = await books.post(
        date=JAN,
        id=uuid4(),
        description="Shared expense",
        postings=(
            (expense, 9_000),
            (expense, 4_500),
            (bank, -13_500),
        ),
    )
    expense_total = 13_500
    assert await books.balance(expense) == expense_total
    with pytest.raises(ValueError, match="not found"):
        await books.reverse(uuid4(), date=FEB, id=uuid4(), description="Unknown entry")
    await books.reverse(entry.id, date=FEB, id=uuid4(), description="Returned")
    original, reversal = await books.journal()
    assert original == entry
    assert [item.amount for item in reversal.postings] == [-9000, -4500, expense_total]
    assert await books.balance(expense) == 0


async def test_invalid_transfers(session: AsyncSession) -> None:
    """Reject invalid transfers without posting."""
    books = Accounting(session)
    cash = "1000"
    rent = "6000"
    with pytest.raises(ValueError, match="distinct"):
        await books.transfer(date=JAN, id=uuid4(), debit=" 1000 ", credit=cash, amount=2_000, description="Same code")
    with pytest.raises(ValueError, match="account"):
        await books.transfer(date=JAN, id=uuid4(), debit="  ", credit=cash, amount=2_000, description="Blank code")
    with pytest.raises(ValueError, match="positive"):
        await books.transfer(date=JAN, id=uuid4(), debit=rent, credit=cash, amount=-2_000, description="Rent")
    assert not await books.journal()
