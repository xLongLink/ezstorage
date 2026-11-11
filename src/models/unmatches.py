from uuid import UUID
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import CheckConstraint, UniqueConstraint


class Unmatch(Audit, table=True):
    """An immutable record of removing one invoice or bill payment allocation."""

    __table_args__ = (
        CheckConstraint(
            "(invoice_id IS NOT NULL AND bill_id IS NULL) OR "
            "(invoice_id IS NULL AND bill_id IS NOT NULL)",
            name="ck_unmatch_document",
        ),
        CheckConstraint("allocation_version > 0", name="ck_unmatch_version"),
        CheckConstraint("length(trim(reason)) > 0", name="ck_unmatch_reason"),
        UniqueConstraint("transaction_id", "allocation_version"),
    )

    # Removed allocation
    id: int | None = Field(default=None, primary_key=True)
    bill_id: int | None = Field(default=None, foreign_key="bill.id", index=True)
    invoice_id: int | None = Field(default=None, foreign_key="invoice.id", index=True)
    request_id: UUID = Field(unique=True)
    transaction_id: int = Field(foreign_key="transaction.id", index=True)
    allocation_version: int

    # Correction details
    reason: str = Field(max_length=500)
