import pytest
from uuid import uuid4
from pathlib import Path
from datetime import date
from sqlmodel import Session, SQLModel, create_engine
from ezstorages import models, sqlite
from ezstorages.sync import Ledger


def _deposit(ledger: Ledger) -> models.Entry:
    bank = "bank"
    capital = "capital"
    amount = 100_000
    entry = ledger.transfer(
        debit=bank,
        credit=capital,
        amount=amount,
        date=date(2026, 1, 1),
        id=uuid4(),
        description="Owner deposit",
    )
    assert ledger.balance(bank) == amount
    return entry


def test_sync_transaction_boundaries(tmp_path: Path) -> None:
    """Persist successful host transactions and discard failed ones."""
    engine = create_engine(f"sqlite:///{tmp_path / 'books.db'}")
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session, session.begin():
            ledger = Ledger(session)
            entry = _deposit(ledger)

        def correct(ledger: Ledger) -> None:
            ledger.reverse(entry.id, date=entry.date, id=uuid4(), description="Duplicate deposit")
            assert all(balance.net == 0 for balance in ledger.trial_balance())
            ledger.close_period(date(2026, 2, 1), entry.date)

        with pytest.raises(ValueError, match="Period start must not exceed end"), Session(engine) as session, session.begin():
            correct(Ledger(session))

        with Session(engine) as session, session.begin():
            ledger = Ledger(session)
            assert ledger.journal() == (entry,)
    finally:
        engine.dispose()


def test_sync_shares_host_transaction() -> None:
    """Leave a caller's session and outer transaction usable after a savepoint rollback."""
    engine = create_engine("sqlite:///:memory:")
    sqlite.configure(engine)
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session, session.begin():
            ledger = Ledger(session)
            with session.begin_nested() as savepoint:
                entry = _deposit(ledger)
                assert ledger.journal() == (entry,)
                savepoint.rollback()
            assert session.in_transaction()
            assert ledger.journal() == ()
            _deposit(ledger)
        with Session(engine) as session, session.begin():
            ledger = Ledger(session)
            assert len(ledger.journal()) == 1
    finally:
        engine.dispose()
