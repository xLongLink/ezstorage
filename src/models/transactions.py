from uuid import UUID
from datetime import date, datetime
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import Index, BigInteger, CheckConstraint, text


class Transaction(Audit, table=True):
    """Money received or paid, optionally linked to a customer invoice."""

    __table_args__ = (
        CheckConstraint("amount_cents > 0"),
        CheckConstraint("direction IN ('in', 'out')"),
        CheckConstraint("invoice_id IS NULL OR direction = 'in'"),
        Index(
            "ix_transaction_active_invoice",
            "invoice_id",
            sqlite_where=text("voided_at IS NULL"),
            postgresql_where=text("voided_at IS NULL"),
        ),
        Index("uq_transaction_payment_request", "request_id", unique=True),
    )

    # Transaction details
    id: int | None = Field(default=None, primary_key=True)
    date: date
    direction: str = Field(max_length=3)
    account_id: int = Field(foreign_key="account.id")
    invoice_id: int | None = Field(default=None, foreign_key="invoice.id")
    request_id: UUID | None = None
    description: str = Field(max_length=255)
    amount_cents: int = Field(sa_type=BigInteger)

    # Void details
    voided_at: datetime | None = None
    void_reason: str | None = Field(default=None, max_length=500)
