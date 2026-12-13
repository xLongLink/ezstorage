from uuid import UUID
from datetime import date, datetime
from sqlalchemy import Index, DateTime, MetaData, BigInteger, ForeignKey, CheckConstraint, UniqueConstraint, ForeignKeyConstraint
from sqlalchemy.orm import Mapped, DeclarativeBase, mapped_column


class Base(DeclarativeBase):
    """Expose accounting metadata for host-managed schema discovery."""

    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        },
    )


class Ledger(Base):
    """Define an independent accounting scope."""

    __tablename__ = "bh_ledgers"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    currency: Mapped[str | None]


class ClosedPeriod(Base):
    """Store immutable fiscal period locks."""

    __tablename__ = "bh_closed_periods"
    __table_args__ = (CheckConstraint("start_date <= end_date", name="period_order"),)
    ledger_id: Mapped[UUID] = mapped_column(ForeignKey("bh_ledgers.id"), primary_key=True)
    start: Mapped[date] = mapped_column("start_date", primary_key=True)
    end: Mapped[date] = mapped_column("end_date")
    actor: Mapped[str]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Account(Base):
    """Define a ledger-local account."""

    __tablename__ = "bh_accounts"
    __table_args__ = (UniqueConstraint("ledger_id", "id"), UniqueConstraint("ledger_id", "code"))
    id: Mapped[UUID] = mapped_column(primary_key=True)
    ledger_id: Mapped[UUID] = mapped_column(ForeignKey("bh_ledgers.id"))
    code: Mapped[str]
    name: Mapped[str | None]
    kind: Mapped[str] = mapped_column(default="unclassified", server_default="unclassified")


class Entry(Base):
    """Store posted journal provenance and idempotency."""

    __tablename__ = "bh_entries"
    __table_args__ = (
        Index("ix_bh_entries_date", "date"),
        UniqueConstraint("ledger_id", "id"),
        UniqueConstraint("ledger_id", "key"),
        UniqueConstraint("ledger_id", "reversal_of"),
        ForeignKeyConstraint(["ledger_id", "reversal_of"], ["bh_entries.ledger_id", "bh_entries.id"]),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    ledger_id: Mapped[UUID] = mapped_column(ForeignKey("bh_ledgers.id"))
    date: Mapped[date]
    key: Mapped[str]
    description: Mapped[str]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor: Mapped[str]
    reversal_of: Mapped[UUID | None]


class Line(Base):
    """Store ordered postings in exact signed minor units."""

    __tablename__ = "bh_lines"
    __table_args__ = (
        ForeignKeyConstraint(["ledger_id", "entry_id"], ["bh_entries.ledger_id", "bh_entries.id"]),
        ForeignKeyConstraint(["ledger_id", "account_id"], ["bh_accounts.ledger_id", "bh_accounts.id"]),
        CheckConstraint("units != 0 AND units BETWEEN -9000000000000000000 AND 9000000000000000000", name="units"),
        CheckConstraint("position >= 0", name="position"),
    )
    entry_id: Mapped[UUID] = mapped_column(primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    ledger_id: Mapped[UUID]
    account_id: Mapped[UUID] = mapped_column(index=True)
    units: Mapped[int] = mapped_column(BigInteger)
    cost_center: Mapped[str | None]
    currency: Mapped[str | None]
    foreign_units: Mapped[int | None] = mapped_column(BigInteger)
