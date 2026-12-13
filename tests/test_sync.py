import pytest
from decimal import Decimal
from pathlib import Path
from datetime import date
from ezstorages import Accounting, models, schemas, database
from sqlalchemy.orm import Session


def _deposit(books: Accounting) -> schemas.Entry:
    books.initialize(currency="CHF")
    bank = books.create_account(code="bank", kind="cash")
    capital = books.create_account(code="capital", kind="equity")
    entry = books.transfer(
        debit=bank,
        credit=capital,
        amount="1000.00",
        date=date(2026, 1, 1),
        key="deposit",
        description="Owner deposit",
    )
    assert books.balance(bank) == Decimal("1000.00")
    return entry


def test_sync_transaction_boundaries(tmp_path: Path) -> None:
    """Persist successful host transactions and discard failed ones."""
    engine = database.create_engine(f"sqlite:///{tmp_path / 'books.db'}")
    try:
        models.Base.metadata.create_all(engine)
        with Session(engine) as session, session.begin():
            books = Accounting(session, actor="owner")
            entry = _deposit(books)

        def correct(books: Accounting) -> None:
            books.reverse(entry.id, date=entry.date, key="correction", description="Duplicate deposit")
            assert all(balance.net == 0 for balance in books.trial_balance())
            books.close_period(date(2026, 2, 1), entry.date)

        with pytest.raises(ValueError, match="Period start must not exceed end"), Session(engine) as session, session.begin():
            correct(Accounting(session, actor="owner"))

        with Session(engine) as session, session.begin():
            books = Accounting(session, actor="owner")
            assert books.journal() == (entry,)
    finally:
        engine.dispose()


def test_sync_shares_host_transaction() -> None:
    """Leave a caller's session and outer transaction usable after a savepoint rollback."""
    engine = database.create_engine("sqlite:///:memory:")
    try:
        models.Base.metadata.create_all(engine)
        with Session(engine) as session, session.begin():
            books = Accounting(session, actor="owner")
            with session.begin_nested() as savepoint:
                entry = _deposit(books)
                assert books.journal() == (entry,)
                savepoint.rollback()
            assert session.in_transaction()
            assert session.get(models.Settings, 1) is None
            _deposit(books)
        with Session(engine) as session, session.begin():
            books = Accounting(session, actor="owner")
            assert len(books.journal()) == 1
    finally:
        engine.dispose()
