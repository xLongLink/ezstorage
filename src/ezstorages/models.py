from uuid import UUID, uuid4
from datetime import date, datetime
from ezstorages import money
from sqlalchemy import Index, DateTime, MetaData, BigInteger, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, DeclarativeBase, relationship, mapped_column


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


class Settings(Base):
    """Serialize accounting operations and identify the source of detached reports."""

    __tablename__ = "bh_ledgers"
    __table_args__ = (CheckConstraint("singleton = 1", name="singleton"),)
    singleton: Mapped[int] = mapped_column(primary_key=True, autoincrement=False, default=1)
    source_id: Mapped[UUID] = mapped_column(default=uuid4)
    currency: Mapped[str | None]


class ClosedPeriod(Base):
    """Store immutable fiscal period locks."""

    __tablename__ = "bh_closed_periods"
    __table_args__ = (CheckConstraint("start_date <= end_date", name="period_order"),)
    start: Mapped[date] = mapped_column("start_date", primary_key=True)
    end: Mapped[date] = mapped_column("end_date")
    actor: Mapped[str]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Account(Base):
    """Define an account in the database's chart."""

    __tablename__ = "bh_accounts"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str | None]
    _legacy_kind: Mapped[str] = mapped_column("kind", server_default="unclassified", deferred=True)


class Entry(Base):
    """Store posted journal provenance and idempotency."""

    __tablename__ = "bh_entries"
    __table_args__ = (Index("ix_bh_entries_date", "date"),)
    id: Mapped[UUID] = mapped_column(primary_key=True)
    date: Mapped[date]
    key: Mapped[str] = mapped_column(unique=True)
    description: Mapped[str]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor: Mapped[str]
    reversal_of: Mapped[UUID | None] = mapped_column(ForeignKey("bh_entries.id"), unique=True)
    lines: Mapped[list["Line"]] = relationship(order_by="Line.position", viewonly=True, lazy="raise")


class Line(Base):
    """Store ordered postings in exact signed minor units."""

    __tablename__ = "bh_lines"
    __table_args__ = (
        CheckConstraint(f"units != 0 AND units BETWEEN -{money.MAX_UNITS} AND {money.MAX_UNITS}", name="units"),
        CheckConstraint(
            "(currency IS NULL AND foreign_units IS NULL) OR "
            "(currency IS NOT NULL AND foreign_units IS NOT NULL "
            "AND length(currency) = 3 "
            "AND substr(currency, 1, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 2, 1) BETWEEN 'A' AND 'Z' "
            "AND substr(currency, 3, 1) BETWEEN 'A' AND 'Z' "
            "AND foreign_units = CAST(foreign_units AS BIGINT) "
            f"AND foreign_units BETWEEN -{money.MAX_UNITS} AND {money.MAX_UNITS} "
            "AND ((units > 0 AND foreign_units > 0) OR (units < 0 AND foreign_units < 0)))",
            name="foreign_amount",
        ),
        CheckConstraint("position >= 0", name="position"),
    )
    entry_id: Mapped[UUID] = mapped_column(ForeignKey("bh_entries.id"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[UUID] = mapped_column(ForeignKey("bh_accounts.id"), index=True)
    units: Mapped[int] = mapped_column(BigInteger)
    _legacy_cost_center: Mapped[str | None] = mapped_column("cost_center", deferred=True)
    currency: Mapped[str | None]
    foreign_units: Mapped[int | None] = mapped_column(BigInteger)
