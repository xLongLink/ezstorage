import datetime as dt
from uuid import UUID
from sqlmodel import Field, SQLModel, Relationship
from sqlalchemy import DateTime
from ezstorages.models.line import Line


class Entry(SQLModel, table=True):
    """Store posted journal provenance and idempotency."""

    __tablename__ = "entries"

    id: UUID = Field(primary_key=True)
    date: dt.date = Field(index=True)
    key: str = Field(unique=True)
    description: str
    recorded_at: dt.datetime = Field(sa_type=DateTime(timezone=True))
    actor: str
    reversal_of: UUID | None = Field(default=None, foreign_key="entries.id", unique=True)
    lines: list[Line] = Relationship(sa_relationship_kwargs={"order_by": Line.position, "viewonly": True, "lazy": "joined"})
