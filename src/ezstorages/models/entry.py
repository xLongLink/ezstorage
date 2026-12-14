from uuid import UUID
from datetime import date, datetime
from sqlalchemy import Index, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, relationship, mapped_column
from ezstorages.models.base import Base
from ezstorages.models.line import Line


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
    lines: Mapped[list[Line]] = relationship(order_by=Line.position, viewonly=True, lazy="raise")
