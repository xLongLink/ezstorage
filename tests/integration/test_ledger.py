import pytest
from uuid import uuid4
from decimal import Decimal
from datetime import date
from ezstorages import schemas
from ezstorages.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession

JAN = date(2026, 1, 1)
FEB = date(2026, 2, 1)


async def test_taxable_sale_trial_balance(session: AsyncSession) -> None:
    """Reconcile a tax-inclusive receipt without counting tax as revenue."""
    books = Accounting(session, actor="checkout:7")
    await books.initialize(currency="EUR")
    assert await books.chart() == ()
    bank = await books.create_account(code="till")
    vat = await books.create_account(code="tax-due")
    sales = await books.create_account(code="meals")
    invoice = schemas.Journal(
        date=JAN,
        key="invoice",
        description="Cash sale",
        postings=(
            schemas.Posting(account_id=bank.id, amount="108.10"),
            schemas.Posting(account_id=sales.id, amount="-100.00"),
            schemas.Posting(account_id=vat.id, amount="-8.10"),
        ),
    )
    await books.post(invoice)
    balances = await books.trial_balance()
    assert {row.account.id: row.net for row in balances} == {
        bank.id: Decimal("108.10"),
        sales.id: Decimal("-100.00"),
        vat.id: Decimal("-8.10"),
    }


async def test_close_retry_and_correct(session: AsyncSession) -> None:
    """Preserve the closed month and offset an error in the next one."""
    books = Accounting(session, actor="owner")
    await books.initialize(currency="CHF")
    rent = await books.create_account(code="6000", name="Rent")
    bank = await books.create_account(code="1000", name="Bank")
    assert await books.chart() == (bank, rent)
    original = await books.transfer(date=JAN, key="rent", debit=rent, credit=bank, amount="150.01", description="January rent")
    close = await books.close_period(JAN, date(2026, 1, 31))
    assert await books.closed_periods() == (close,)
    assert await books.close_period(close.start, close.end) == close
    with pytest.raises(ValueError, match="overlap"):
        await books.close_period(close.end, FEB)
    assert await books.transfer(date=JAN, key="rent", debit=rent, credit=bank, amount="150.01", description="January rent") == original
    with pytest.raises(ValueError, match="closed"):
        await books.reverse(original.id, date=close.end, key="undo", description="Duplicate invoice")
    reversal = await books.reverse(original.id, date=FEB, key="undo", description="Duplicate invoice")
    assert reversal.reversal_of == original.id
    assert await books.reverse(original.id, date=FEB, key="undo", description="Duplicate invoice") == reversal
    with pytest.raises(ValueError, match="already reversed"):
        await books.reverse(original.id, date=FEB, key="again", description="Duplicate invoice")
    assert await books.journal() == (original, reversal)
    assert await books.balance(bank, schemas.ReportFilter(end=close.end)) == Decimal("-150.01")
    assert await books.balance(bank) == 0


async def test_foreign_reversal(session: AsyncSession) -> None:
    """Offset source and base amounts without changing the original journal."""
    books = Accounting(session, actor="owner")
    await books.initialize(currency="CHF")
    expense = await books.create_account(code="6100")
    bank = await books.create_account(code="1000")
    request = schemas.Journal(
        date=JAN,
        key="invoice",
        description="Shared expense",
        postings=(
            schemas.Posting(account_id=expense.id, amount="90", currency="EUR", foreign_amount="100"),
            schemas.Posting(account_id=expense.id, amount="45", currency="EUR", foreign_amount="50"),
            schemas.Posting(account_id=bank.id, amount="-135"),
        ),
    )
    entry = await books.post(request)
    assert await books.balance(expense) == Decimal(135)
    with pytest.raises(ValueError, match="not found"):
        await books.reverse(uuid4(), date=FEB, key="undo", description="Unknown entry")
    await books.reverse(entry.id, date=FEB, key="undo", description="Returned")
    original, reversal = await books.journal()
    assert original == entry
    assert [(line.amount, line.foreign_amount, line.currency) for line in reversal.postings] == [
        (-90, -100, "EUR"),
        (-45, -50, "EUR"),
        (135, None, None),
    ]
    assert await books.balance(expense) == 0


async def test_invalid_transfers(session: AsyncSession) -> None:
    """Reject inconsistent currencies or ambiguous transfers without posting."""
    books = Accounting(session, actor="owner")
    await books.initialize(currency="CHF")
    cash = await books.create_account(code="1000")
    rent = await books.create_account(code="6000")
    with pytest.raises(ValueError, match="positive"):
        await books.transfer(date=JAN, key="rent", debit=rent, credit=cash, amount="-20", description="Rent")
    with pytest.raises(ValueError, match="distinct ledger currency"):
        await books.post(
            schemas.Journal(
                date=JAN,
                key="rent",
                description="Rent",
                postings=(
                    schemas.Posting(account_id=rent.id, amount=20, currency="CHF", foreign_amount=30),
                    schemas.Posting(account_id=cash.id, amount=-20),
                ),
            ),
        )
    assert not await books.journal()
