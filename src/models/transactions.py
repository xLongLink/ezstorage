from datetime import date
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import BigInteger, CheckConstraint


class Transaction(Audit, table=True):
    """Money received or paid, optionally linked to a customer invoice."""

    __table_args__ = (
        CheckConstraint("amount_cents > 0"),
        CheckConstraint("direction IN ('in', 'out')"),
        CheckConstraint("invoice_id IS NULL OR direction = 'in'"),
    )

    # Transaction details
    id: int | None = Field(default=None, primary_key=True)
    date: date
    direction: str = Field(max_length=3)
    invoice_id: int | None = Field(default=None, foreign_key="invoice.id", unique=True)
    description: str = Field(max_length=255)
    amount_cents: int = Field(sa_type=BigInteger)
