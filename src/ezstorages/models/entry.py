import datetime as dt
from uuid import UUID
from sqlmodel import Field, SQLModel, Relationship
from sqlalchemy import DateTime
from ezstorages.models.posting import Posting


class Entry(SQLModel, table=True):
    """Store posted journal provenance and idempotency."""

    __tablename__ = "accounting_entries"

    id: UUID = Field(primary_key=True)
    description: str
    date: dt.date = Field(index=True)
    recorded_at: dt.datetime = Field(sa_type=DateTime(timezone=True))
    reversal_of: UUID | None = Field(default=None, foreign_key="accounting_entries.id", unique=True)
    postings: list[Posting] = Relationship(
        sa_relationship_kwargs={"order_by": Posting.position, "cascade": "save-update, expunge", "lazy": "joined"},
    )

    def __str__(self) -> str:
        """Summarize the journal entry.

        Returns:
            The entry date and number of postings.

        """
        return f"Entry(date='{self.date}', postings={len(self.postings)})"
