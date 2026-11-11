from uuid import UUID
from datetime import date, datetime
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import Index, BigInteger, CheckConstraint, text


class Transaction(Audit, table=True):
    """Money received or paid, optionally settling a customer invoice or supplier bill."""

    __table_args__ = (
        CheckConstraint("amount_cents > 0"),
        CheckConstraint("direction IN ('in', 'out')"),
        CheckConstraint("invoice_id IS NULL OR direction = 'in'"),
        CheckConstraint("bill_id IS NULL OR direction = 'out'"),
        CheckConstraint("invoice_id IS NULL OR bill_id IS NULL"),
        CheckConstraint(
            "allocation_version >= 0", name="ck_transaction_allocation_version"
        ),
        CheckConstraint(
            "allocation_version > 0 OR (invoice_id IS NULL AND bill_id IS NULL)",
            name="ck_transaction_allocation_state",
        ),
        Index(
            "ix_transaction_active_invoice",
            "invoice_id",
            sqlite_where=text("voided_at IS NULL"),
            postgresql_where=text("voided_at IS NULL"),
        ),
        Index("uq_transaction_payment_request", "request_id", unique=True),
        Index("uq_transaction_creation_request", "creation_request_id", unique=True),
        Index(
            "ix_transaction_active_bill",
            "bill_id",
            sqlite_where=text("voided_at IS NULL"),
            postgresql_where=text("voided_at IS NULL"),
        ),
    )

    # Transaction details
    id: int | None = Field(default=None, primary_key=True)
    date: date
    direction: str = Field(max_length=3)
    bill_id: int | None = Field(default=None, foreign_key="bill.id")
    account_id: int = Field(foreign_key="account.id")
    category_id: int | None = Field(default=None, foreign_key="category.id", index=True)
    invoice_id: int | None = Field(default=None, foreign_key="invoice.id")
    request_id: UUID | None = None
    description: str = Field(max_length=255)
    amount_cents: int = Field(sa_type=BigInteger)
    creation_request_id: UUID | None = None
    initial_category_id: int | None = Field(default=None, foreign_key="category.id")

    # Allocation revision
    allocation_version: int = Field(default=0)

    # Void details
    voided_at: datetime | None = None
    void_reason: str | None = Field(default=None, max_length=500)
