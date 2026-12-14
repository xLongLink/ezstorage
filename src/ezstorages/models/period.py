from datetime import date, datetime
from sqlalchemy import DateTime, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from ezstorages.models.base import Base


class ClosedPeriod(Base):
    """Store immutable fiscal period locks."""

    __tablename__ = "bh_closed_periods"
    __table_args__ = (CheckConstraint("start_date <= end_date", name="period_order"),)
    start: Mapped[date] = mapped_column("start_date", primary_key=True)
    end: Mapped[date] = mapped_column("end_date")
    actor: Mapped[str]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
