import pytest
from tests import helpers
from decimal import Decimal
from pathlib import Path
from datetime import date
from contextlib import closing
from ezstorages import Ledger
from concurrent.futures import ThreadPoolExecutor


def test_transaction_expressions() -> None:
    """Build without writing, then infer totals on either side in cents."""
    ledger = Ledger()
    with closing(ledger):
        cash = ledger["cash"]
        sale = (ledger["repairs"](80.005) + ledger["vat"](20.005)) >> cash
        assert ledger.journal() == ()
        ledger += sale @ "2026-01-02"
        ledger += (cash >> (ledger["power"](3_000) + ledger["rent"](5_000))) @ "2026-01-03"
        assert cash.balance(end="2026-01-02") == Decimal("100.02")
        assert cash.balance() == Decimal("20.02")
        ledger += ledger["repairs"] >> cash(100)
        assert cash.balance() == Decimal("21.02")


def test_expression_validation() -> None:
    """Reject mixed ledgers and ambiguous or invalid entries before posting."""
    ledger = Ledger()
    other = Ledger()
    with closing(ledger), closing(other):
        cash = ledger["cash"]
        sales = ledger["sales"]
        with pytest.raises(TypeError, match="amount"):
            ledger += sales >> cash
        with pytest.raises(ValueError, match="positive"):
            ledger += sales >> cash(-100)
        with pytest.raises(ValueError, match="distinct"):
            ledger += cash >> cash(100)
        with pytest.raises(ValueError, match="totals"):
            ledger += sales(100) >> cash(99)
        with pytest.raises(ValueError, match="same ledger"):
            ledger += (sales(100) + other["tax"](20)) >> cash
        with pytest.raises(ValueError, match="same ledger"):
            ledger += sales >> other["cash"](100)
        with pytest.raises(ValueError, match="same ledger"):
            other += sales >> cash(100)
        with pytest.raises(ValueError, match="date"):
            ledger.record((sales >> cash(100)) @ "2026-01-01", date="2026-01-02")
        assert ledger.journal() == other.journal() == ()


def test_string_dates() -> None:
    """Normalize dates before retries, filtering, reversals and period locks."""
    with closing(Ledger()) as ledger:
        cash = ledger["cash"]
        amount = 1200
        payment = ledger["income"] >> cash(amount)
        sale = ledger.record(payment @ "2 January 2026")
        assert sale.date == date(2026, 1, 2)
        retry = ledger.record(payment, date="2026-01-02", id=sale.id)
        assert retry.id == sale.id
        cost = 200
        fee = ledger.post(date="January 3, 2026", description="Fee", postings=[("cash", -cost), ("fees", cost)])
        assert cash.balance(start="2026-01-03", end="3 January 2026") == Decimal("-2.00")
        assert cash.journal(start="January 3, 2026") == (fee,)
        rows = ledger.balance(start="2026-01-03", end="2026-01-03")
        assert next(row.net for row in rows if row.account == "fees") == Decimal("2.00")
        ledger.reverse(fee.id, date="4 January 2026", description="Cancel fee")
        assert cash.balance() == Decimal("12.00")
        period = ledger.close_period("2 January 2026", "January 4, 2026")
        assert (period.start, period.end) == (sale.date, date(2026, 1, 4))
        with pytest.raises(ValueError, match="closed period"):
            ledger.record(payment, date="2026-01-03", description="Late sale")
        assert cash.balance() == Decimal("12.00")


def test_invalid_string_dates() -> None:
    """Reject invalid dates and reversed ranges without changing the ledger."""
    with closing(Ledger()) as ledger:
        cash = ledger["cash"]
        for invalid in ("not a date", "2026-02", "12:30", "03/04/2026", "January 2"):
            with pytest.raises(ValueError, match="accounting date"):
                ledger.record(ledger["income"] >> cash(100), date=invalid, description="Invalid sale")
        with pytest.raises(ValueError, match="2026-02-30"):
            ledger.close_period("2026-02-30", "2026-03-01")
        with pytest.raises(ValueError, match="Period start must not exceed end"):
            ledger.close_period("January 10, 2026", "January 2, 2026")
        with pytest.raises(ValueError, match="Report start must not exceed end"):
            cash.balance(start="January 10, 2026", end="January 2, 2026")
        assert ledger.journal() == ()
        assert ledger.closed_periods() == ()


def test_float_amounts() -> None:
    """Round signed amounts to cents before balancing and matching retries."""
    with closing(Ledger()) as ledger:
        cash = ledger["cash"]
        sale = ledger.record(ledger["income"] >> cash(1.005))
        cents = 101
        assert cash.balance() == Decimal("1.01")
        ledger.record(ledger["income"] >> cash(cents), date=sale.date, id=sale.id)
        ledger.post(date=sale.date, description="Refund", postings=[("income", 1.005), ("cash", -1.005)])
        assert cash.balance() == 0
        assert ledger["income"].balance() == 0


@pytest.mark.parametrize("amount", [float("inf"), float("nan"), 0.004])
def test_invalid_float_amounts(amount: float) -> None:
    """Reject nonfinite amounts and amounts that round to zero."""
    with closing(Ledger()) as ledger:
        with pytest.raises(ValueError, match=r"finite|nonzero"):
            ledger.record(ledger["income"] >> ledger["cash"](amount))
        assert not ledger.journal()


def test_account_movements() -> None:
    """Filter complete entries by account and preserve the debit and credit signs."""
    with closing(Ledger()) as ledger:
        cash = ledger["cash"]
        payment = ledger["income"] >> cash(1200)
        sale = ledger.record(payment, description="Sale")
        deposit = ledger.record(cash >> ledger["bank"](500), description="Deposit")
        ledger.post(date=sale.date, description="Fee", postings=[("fees", 20), ("bank", -20)])
        ledger.record(payment, description="Sale", id=sale.id, date=sale.date)
        assert str(cash.balance()) == "7.00"
        assert str(ledger["bank"].balance()) == "4.80"
        assert str(ledger["income"].balance()) == "-12.00"
        bank, drawer, fees, income = ledger.balance()
        assert (drawer.debit, drawer.credit, drawer.net) == (Decimal("12.00"), Decimal("5.00"), cash.balance())
        assert [str(row.net) for row in (bank, drawer, fees, income)] == ["4.80", "7.00", "0.20", "-12.00"]
        entries = {entry.id: entry.postings for entry in cash.journal()}
        assert entries == {sale.id: sale.postings, deposit.id: deposit.postings}


def test_reopen_ledger(tmp_path: Path) -> None:
    """Keep posted entries across standalone database connections."""
    url = f"sqlite:///{tmp_path / 'books.db'}"
    with closing(Ledger(url)) as ledger:
        entry = ledger.post(**helpers.sale())
    with closing(Ledger(url)) as reopened:
        assert reopened.entry(entry.id) == entry


def test_independent_ledgers() -> None:
    """Keep committed entries across calls and isolate separate instances."""
    ledger = Ledger()
    other = Ledger()
    amount = 1200
    request = helpers.sale(amount=amount)
    try:
        original = ledger.post(**request)
        assert other.entry(original.id) is None
        with pytest.raises(ValueError, match="Entry ID"):
            ledger.post(**helpers.sale(original.id, amount=99))
        assert ledger.balance("Cash") == Decimal("12.00")
        reversal = ledger.reverse(original.id, date=original.date, description="Correction")
        assert ledger.entry(reversal.id) == reversal
        assert ledger.balance("Cash") == 0
    finally:
        ledger.close()
        other.close()
    with pytest.raises(RuntimeError, match="closed"):
        ledger.journal()


def test_shared_ledger_retries() -> None:
    """Concurrent callers using the same object record one event once."""
    ledger = Ledger()
    amount = 7500
    request = helpers.sale(amount=amount)
    try:
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = [workers.submit(ledger.post, **request) for _ in range(2)]
        assert results[0].result() == results[1].result()
        assert ledger.balance("Cash") == Decimal("75.00")
    finally:
        ledger.close()
