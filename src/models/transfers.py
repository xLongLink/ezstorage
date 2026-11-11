from uuid import UUID
from datetime import date, datetime
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import Index, BigInteger, CheckConstraint


class Transfer(Audit, table=True):
    """One atomic movement between two company accounts."""

    __table_args__ = (
        CheckConstraint("amount_cents > 0"),
        CheckConstraint("source_id <> destination_id"),
        Index("uq_transfer_creation_request", "creation_request_id", unique=True),
    )

    # Transfer details
    id: int | None = Field(default=None, primary_key=True)
    date: date
    source_id: int = Field(foreign_key="account.id")
    description: str = Field(max_length=255)
    amount_cents: int = Field(sa_type=BigInteger)
    destination_id: int = Field(foreign_key="account.id")
    creation_request_id: UUID | None = None

    # Void details
    voided_at: datetime | None = None
    void_reason: str | None = Field(default=None, max_length=500)
