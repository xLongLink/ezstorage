from uuid import UUID
from datetime import date, datetime
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import Index, BigInteger, text


class Reconciliation(Audit, table=True):
    """A completed bank statement check with retained correction history."""

    __table_args__ = (
        Index("uq_reconciliation_request", "request_id", unique=True),
        Index(
            "uq_reconciliation_active_date",
            "account_id",
            "date",
            unique=True,
            sqlite_where=text("voided_at IS NULL"),
            postgresql_where=text("voided_at IS NULL"),
        ),
    )

    # Statement details
    id: int | None = Field(default=None, primary_key=True)
    date: date
    account_id: int = Field(foreign_key="account.id")
    request_id: UUID
    closing_cents: int = Field(sa_type=BigInteger)
    opening_cents: int = Field(sa_type=BigInteger)

    # Correction details
    voided_at: datetime | None = None
    void_reason: str | None = Field(default=None, max_length=500)
