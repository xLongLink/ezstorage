import pytest
from uuid import uuid4
from decimal import Decimal
from datetime import date
from ezstorage import console, reports, schemas, exceptions, calculations
from ezstorage.asyncio import Accounting
from sqlalchemy.ext.asyncio import AsyncSession

JAN = date(2026, 1, 1)
FEB = date(2026, 2, 1)


async def test_taxable_sale_to_financial_statements(session: AsyncSession, capsys: pytest.CaptureFixture[str]) -> None:
    """Reconcile a tax-inclusive receipt without counting tax as revenue."""
    books = Accounting(session, actor="checkout:7")
    await books.initialize(currency="EUR")
    assert await books.chart() == ()
    bank = await books.create_account(code="till", kind="cash")
    vat = await books.create_account(code="tax-due", kind="liability")
    sales = await books.create_account(code="meals", kind="income")
    split = calculations.calculate_tax("108.10", "0.081", inclusive=True)
    invoice = schemas.Journal(
        date=JAN,
        key="invoice",
        description="Cash sale",
        postings=(
            schemas.Posting(account_id=bank.id, amount=split.gross),
            schemas.Posting(account_id=sales.id, amount=split.net.copy_negate()),
            schemas.Posting(account_id=vat.id, amount=split.tax.copy_negate()),
        ),
    )
    await books.post(invoice)
    entries = await books.journal()
    balances = await books.trial_balance()
    income = reports.income_statement(balances)
    sheet = reports.balance_sheet(balances)
    flow = reports.cash_flow_statement(entries, await books.chart(), schemas.ReportFilter(), activities={vat.id: "operating"})
    assert income.net_income == sheet.total_equity == Decimal(100)
    assert sheet.total_liabilities == Decimal("8.10")
    assert sheet.difference == 0
    assert sheet.total_assets == flow.operating == Decimal("108.10")
    deposit = reports.StatementLine(id="receipt", date=JAN, amount="108.10")
    reconciliation = reports.bank_reconciliation(entries, bank, (deposit,))
    assert reconciliation.difference == 0
    assert reconciliation.matches[0].posting.key == "invoice"
    for report in (income, sheet, flow):
        console.statement(report)
    output = capsys.readouterr().out
    assert "100.00" in output
    assert "8.10" in output
    assert "108.10" in output


async def test_close_retry_and_correct(session: AsyncSession) -> None:
    """Preserve the closed month and offset an error in the next one."""
    books = Accounting(session, actor="owner")
    await books.initialize(currency="CHF")
    rent = await books.create_account(code="6000", name="Rent", kind="expense")
    bank = await books.create_account(code="1000", name="Bank", kind="cash")
    assert await books.chart() == (bank, rent)
    original = await books.transfer(date=JAN, key="rent", debit=rent, credit=bank, amount="150.01", description="January rent")
    close = await books.close_period(JAN, date(2026, 1, 31))
    assert await books.closed_periods() == (close,)
    assert await books.close_period(close.start, close.end) == close
    with pytest.raises(exceptions.AccountingError, match="overlap"):
        await books.close_period(close.end, FEB)
    assert await books.transfer(date=JAN, key="rent", debit=rent, credit=bank, amount="150.01", description="January rent") == original
    with pytest.raises(exceptions.AccountingError, match="closed"):
        await books.reverse(original.id, date=close.end, key="undo", description="Duplicate invoice")
    reversal = await books.reverse(original.id, date=FEB, key="undo", description="Duplicate invoice")
    assert reversal.reversal_of == original.id
    assert await books.reverse(original.id, date=FEB, key="undo", description="Duplicate invoice") == reversal
    with pytest.raises(exceptions.AccountingError, match="already reversed"):
        await books.reverse(original.id, date=FEB, key="again", description="Duplicate invoice")
    assert await books.journal() == (original, reversal)
    assert await books.balance(bank, schemas.ReportFilter(end=close.end)) == Decimal("-150.01")
    assert await books.balance(bank) == 0


async def test_foreign_cost_centers(session: AsyncSession) -> None:
    """Keep original amounts and complete journals while allocating costs by line."""
    books = Accounting(session, actor="owner")
    await books.initialize(currency="CHF")
    expense = await books.create_account(code="6100", kind="expense")
    bank = await books.create_account(code="1000", kind="cash")
    request = schemas.Journal(
        date=JAN,
        key="invoice",
        description="Shared expense",
        postings=(
            schemas.Posting(account_id=expense.id, amount="90", cost_center="A", currency="EUR", foreign_amount="100"),
            schemas.Posting(account_id=expense.id, amount="45", cost_center="B", currency="EUR", foreign_amount="50"),
            schemas.Posting(account_id=bank.id, amount="-135"),
        ),
    )
    entry = await books.post(request)
    selection = schemas.ReportFilter(cost_center="A")
    assert await books.journal(selection) == (entry,)
    assert not await books.journal(schemas.ReportFilter(cost_center="C"))
    assert [row.net for row in await books.trial_balance(selection)] == [0, 90]
    assert await books.balance(expense, selection) == Decimal(90)
    assert await books.balance(expense) == Decimal(135)
    assert await books.balance(bank, selection) == 0
    with pytest.raises(exceptions.AccountingError, match="not found"):
        await books.reverse(uuid4(), date=FEB, key="undo", description="Unknown entry")
    await books.reverse(entry.id, date=FEB, key="undo", description="Returned")
    assert (await books.journal())[1].postings[0].foreign_amount == Decimal(-100)
    assert await books.balance(expense, selection) == 0


async def test_invalid_transfers(session: AsyncSession) -> None:
    """Reject inconsistent currencies or ambiguous transfers without posting."""
    books = Accounting(session, actor="owner")
    await books.initialize(currency="CHF")
    cash = await books.create_account(code="1000")
    rent = await books.create_account(code="6000")
    with pytest.raises(exceptions.AccountingError, match="positive"):
        await books.transfer(date=JAN, key="rent", debit=rent, credit=cash, amount="-20", description="Rent")
    with pytest.raises(exceptions.AccountingError, match="distinct ledger currency"):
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
