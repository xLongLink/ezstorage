import datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    MetaData,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class Ledger(Base):
    __tablename__ = "bh_ledgers"
    __table_args__ = (CheckConstraint("scale BETWEEN 0 AND 9", name="scale"),)
    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str]
    scope: Mapped[str]
    currency: Mapped[str]
    scale: Mapped[int]
    version: Mapped[int] = mapped_column(BigInteger, default=0)


class Account(Base):
    __tablename__ = "bh_accounts"
    __table_args__ = (
        UniqueConstraint("ledger_id", "id"),
        UniqueConstraint("ledger_id", "code"),
        ForeignKeyConstraint(["ledger_id", "parent_id"], ["bh_accounts.ledger_id", "bh_accounts.id"]),
        CheckConstraint("parent_id IS NULL OR parent_id != id", name="not_self_parent"),
        CheckConstraint("kind IN ('asset', 'liability', 'equity', 'revenue', 'expense')", name="kind"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    ledger_id: Mapped[UUID] = mapped_column(ForeignKey("bh_ledgers.id"))
    code: Mapped[str]
    name: Mapped[str]
    kind: Mapped[str]
    parent_id: Mapped[UUID | None]
    active: Mapped[bool] = mapped_column(default=True)
    postable: Mapped[bool]


class Period(Base):
    __tablename__ = "bh_periods"
    __table_args__ = (
        UniqueConstraint("ledger_id", "id"),
        UniqueConstraint("ledger_id", "name"),
        CheckConstraint('"start" <= "end"', name="dates"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    ledger_id: Mapped[UUID] = mapped_column(ForeignKey("bh_ledgers.id"))
    name: Mapped[str]
    fiscal_year: Mapped[str]
    start: Mapped[datetime.date]
    end: Mapped[datetime.date]
    closed_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[str | None]


class Entry(Base):
    __tablename__ = "bh_entries"
    __table_args__ = (
        UniqueConstraint("ledger_id", "id"),
        UniqueConstraint("ledger_id", "key"),
        UniqueConstraint("ledger_id", "reverses_id"),
        ForeignKeyConstraint(["ledger_id", "corrects_id"], ["bh_entries.ledger_id", "bh_entries.id"]),
        ForeignKeyConstraint(["ledger_id", "reverses_id"], ["bh_entries.ledger_id", "bh_entries.id"]),
        ForeignKeyConstraint(["ledger_id", "period_id"], ["bh_periods.ledger_id", "bh_periods.id"]),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    ledger_id: Mapped[UUID] = mapped_column(ForeignKey("bh_ledgers.id"))
    period_id: Mapped[UUID]
    date: Mapped[datetime.date] = mapped_column(index=True)
    key: Mapped[str]
    fingerprint: Mapped[str]
    description: Mapped[str]
    recorded_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True))
    actor: Mapped[str]
    reference: Mapped[str | None]
    corrects_id: Mapped[UUID | None]
    reverses_id: Mapped[UUID | None]


class Line(Base):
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
    dimensions: Mapped[dict[str, str]] = mapped_column(JSON)
    reference: Mapped[str | None]


def register(metadata: MetaData) -> None:
    """Register tables in host metadata before migration discovery."""
    for table in Base.metadata.sorted_tables:
        if table.name in metadata.tables:
            if metadata.tables[table.name] is not table:
                raise ValueError(f"Table already registered: {table.name}")
        else:
            table.to_metadata(metadata)
