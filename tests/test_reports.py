import pytest
from uuid import UUID
from decimal import Decimal, localcontext
from datetime import UTC, date, datetime
from ezstorages import reports, schemas

SOURCE_ID = UUID(int=1)
PERIOD = schemas.ReportFilter(start=date(2026, 1, 1), end=date(2026, 1, 31))


def account(number: int, kind: schemas.AccountKind) -> schemas.Account:
    """Create one account in the shared ledger.

    Returns:
        An account whose code and UUID derive from the supplied number.

    """
    return schemas.Account(id=UUID(int=number), source_id=SOURCE_ID, code=str(number), kind=kind)


def posting(account: schemas.Account, amount: str, cost_center: str | None = None) -> schemas.Posting:
    """Parse a signed amount without floating-point conversion.

    Returns:
        A debit-positive posting for the selected account and cost center.

    """
    return schemas.Posting(account_id=account.id, amount=Decimal(amount), cost_center=cost_center)


def entry(number: int, day: date, *postings: schemas.Posting) -> schemas.Entry:
    """Create a dated journal with deterministic ordering.

    Returns:
        An entry with a fixed recording timestamp and the given posting order.

    """
    return schemas.Entry(
        id=UUID(int=number),
        source_id=SOURCE_ID,
        date=day,
        key=f"entry-{number}",
        description=f"Journal {number}",
        postings=postings,
        recorded_at=datetime(2026, 2, 1, tzinfo=UTC),
        actor="tests",
    )


def balance(account: schemas.Account, amount: str) -> schemas.Balance:
    """Split a signed amount without decimal-context arithmetic.

    Returns:
        A balance with movement on at most one side.

    """
    net = Decimal(amount)
    return schemas.Balance(account=account, debit=max(net, Decimal(0)), credit=net.copy_negate() if net < 0 else Decimal(0), net=net)


def test_general_ledger_orders_lines_and_carries_opening_through_inclusive_dates() -> None:
    """Catch omitted openings, reversed credits, and unstable posting ordering."""
    cash = account(10, "cash")
    income = account(40, "income")
    entries = (
        entry(3, date(2026, 1, 31), posting(cash, "-5"), posting(income, "5")),
        entry(2, date(2026, 1, 1), posting(cash, "20"), posting(cash, "-2"), posting(income, "-18")),
        entry(1, date(2025, 12, 31), posting(cash, "100"), posting(income, "-100")),
        entry(4, date(2026, 2, 1), posting(cash, "999"), posting(income, "-999")),
    )
    ledger = reports.general_ledger(entries, (income, cash), PERIOD)[0]
    assert ledger.account == cash
    assert ledger.opening == Decimal("100.00")
    assert [line.balance for line in ledger.lines] == [Decimal(120), Decimal(118), Decimal(113)]
    assert [line.posting_index for line in ledger.lines] == [0, 1, 0]
    assert ledger.debit == Decimal(20)
    assert ledger.credit == Decimal(7)
    assert ledger.closing == Decimal(113)


def test_general_ledger_cost_center_filters_opening_and_movements() -> None:
    """Catch cost-center leakage into either opening or running balances."""
    expense = account(50, "expense")
    cash = account(10, "cash")
    entries = (
        entry(1, date(2025, 12, 31), posting(expense, "5", "west"), posting(cash, "-5")),
        entry(2, date(2026, 1, 1), posting(expense, "10", "east"), posting(cash, "-10")),
        entry(3, date(2026, 1, 2), posting(expense, "3", "west"), posting(cash, "-3")),
    )
    filters = PERIOD.model_copy(update={"cost_center": "west"})
    ledgers = reports.general_ledger(entries, (expense, cash), filters)
    assert ledgers[0].closing == 0
    assert ledgers[1].opening == Decimal(5)
    assert ledgers[1].closing == Decimal(8)
    assert len(ledgers[1].lines) == 1
    assert ledgers[1].lines[0].cost_center == "west"


def test_statements_include_losses_contra_balances_and_unclosed_earnings() -> None:
    """Catch wrong natural signs, hidden suspense balances, and missing equity earnings."""
    balances = (
        balance(account(10, "cash"), "170"),
        balance(account(20, "asset"), "-10"),
        balance(account(30, "liability"), "-50"),
        balance(account(35, "equity"), "-80"),
        balance(account(40, "income"), "-100"),
        balance(account(50, "expense"), "70"),
    )
    income = reports.income_statement(balances)
    sheet = reports.balance_sheet(balances)
    assert (income.total_income, income.total_expenses, income.net_income) == (Decimal(100), Decimal(70), Decimal(30))
    assert sheet.total_assets == Decimal(160)
    assert sheet.assets[1].amount == Decimal(-10)
    assert sheet.total_liabilities == Decimal(50)
    assert sheet.earnings == Decimal(30)
    assert sheet.total_equity == Decimal(110)
    assert sheet.difference == 0
    loss = reports.income_statement((balance(account(40, "income"), "5"), balance(account(50, "expense"), "10")))
    assert loss.net_income == Decimal(-15)
    suspense = (balance(account(10, "cash"), "10"), balance(account(60, "unclassified"), "-10"))
    assert reports.balance_sheet(suspense).difference == Decimal(10)
    assert reports.balance_sheet(suspense).unclassified[0].amount == Decimal(-10)
    assert reports.income_statement(suspense).unclassified[0].amount == Decimal(-10)


def test_reports_ignore_decimal_context_and_support_aggregate_values_above_posting_limit() -> None:
    """Catch rounding or overflow when many legal postings accumulate."""
    cash, income = account(10, "cash"), account(40, "income")
    huge = "90000000000000000.00"
    entries = tuple(entry(number, date(2026, 1, 1), posting(cash, huge), posting(income, f"-{huge}")) for number in (1, 2))
    balances = (balance(cash, "180000000000000000.00"), balance(income, "-180000000000000000.00"))
    with localcontext() as context:
        context.prec = 2
        assert reports.general_ledger(entries, (cash, income), PERIOD)[0].closing == Decimal(180000000000000000)
        assert reports.income_statement(balances).net_income == Decimal(180000000000000000)
        assert reports.balance_sheet(balances).difference == 0


def test_reports_reject_mixed_ledgers_duplicates_unknown_accounts_and_inexact_money() -> None:
    """Prevent double counting, cross-ledger totals, and fractional-cent rounding."""
    cash, income = account(10, "cash"), account(40, "income")
    journal = entry(1, date(2026, 1, 1), posting(cash, "10"), posting(income, "-10"))
    foreign = cash.model_copy(update={"source_id": UUID(int=999)})
    with pytest.raises(ValueError, match="one ledger"):
        reports.income_statement((balance(cash, "0"), balance(foreign.model_copy(update={"id": UUID(int=999)}), "0")))
    with pytest.raises(ValueError, match="one ledger"):
        reports.general_ledger((journal,), (foreign, income.model_copy(update={"source_id": foreign.source_id})), PERIOD)
    with pytest.raises(ValueError, match="Duplicate entry"):
        reports.general_ledger((journal, journal), (cash, income), PERIOD)
    with pytest.raises(ValueError, match="unknown account"):
        reports.general_ledger((journal,), (cash,), PERIOD)
    with pytest.raises(ValueError, match="Duplicate account"):
        reports.balance_sheet((balance(cash, "0"), balance(cash, "0")))
    with pytest.raises(ValueError, match="fractional"):
        reports.income_statement((balance(income, "-0.001"),))
