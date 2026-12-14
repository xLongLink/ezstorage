import pytest
from tests import helpers
from pathlib import Path
from contextlib import closing
from ezstorages import Ledger
from concurrent.futures import ThreadPoolExecutor


def test_account_movements() -> None:
    """Filter complete entries by account and preserve the debit and credit signs."""
    with closing(Ledger()) as ledger:
        cash = ledger["cash"]
        sale = cash.debit(credit="income", amount=1200, description="Sale")
        deposit = cash.credit(debit="bank", amount=500, description="Deposit")
        ledger.post(date=sale.date, description="Fee", postings=[("fees", 20), ("bank", -20)])
        cash.debit(credit="income", amount=1200, description="Sale", id=sale.id, date=sale.date)
        remaining_cash = 700
        bank_after_fee = 480
        assert cash.balance() == remaining_cash
        assert ledger["bank"].balance() == bank_after_fee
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
        assert ledger.balance("Cash") == amount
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
        assert ledger.balance("Cash") == amount
    finally:
        ledger.close()
