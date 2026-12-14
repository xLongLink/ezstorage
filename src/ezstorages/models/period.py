from datetime import date, datetime
from sqlmodel import Field, SQLModel
from sqlalchemy import DateTime, CheckConstraint


class ClosedPeriod(SQLModel, table=True):
    """Store immutable fiscal period locks."""

    __tablename__ = "closed_periods"
    __table_args__ = (CheckConstraint('start <= "end"'),)

    start: date = Field(primary_key=True)
    end: date
    actor: str
    recorded_at: datetime = Field(sa_type=DateTime(timezone=True))
