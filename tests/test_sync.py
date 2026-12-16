import pytest
from uuid import uuid4
from decimal import Decimal
from pathlib import Path
from datetime import date
from sqlmodel import Session, SQLModel, create_engine
from ezstorages import models, sqlite
from ezstorages.sync import Ledger


def _deposit(ledger: Ledger) -> models.Entry:
    bank = "bank"
    capital = "capital"
    amount = 1_000
    entry = ledger.post(
        postings=[(bank, amount), (capital, -amount)],
        date=date(2026, 1, 1),
        id=uuid4(),
        description="Owner deposit",
    )
    retry = ledger.record(ledger[capital] >> ledger[bank](amount), date=entry.date, id=entry.id, description="Owner deposit")
    assert retry.id == entry.id
    assert ledger.balance(bank) == Decimal("1000.00")
    return entry


def test_unsupported_host_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never post without a supported locking strategy."""
    engine = create_engine("sqlite://")
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session, session.begin():
            ledger = Ledger(session)
            with monkeypatch.context() as patch:
                patch.setattr(engine.dialect, "name", "unsupported")
                with pytest.raises(ValueError, match="SQLite or PostgreSQL"):
                    _deposit(ledger)
            assert ledger.journal() == ()
    finally:
        engine.dispose()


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
            assert {row.account: row.net for row in ledger.balance()} == {"bank": 0, "capital": 0}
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
