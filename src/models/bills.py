from datetime import date
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import BigInteger, CheckConstraint, UniqueConstraint


class Bill(Audit, table=True):
    """A supplier bill with contact details retained independently of cash paid."""

    __table_args__ = (
        UniqueConstraint("contact_id", "number"),
        CheckConstraint("amount_cents > 0"),
        CheckConstraint("due_on >= issued_on"),
    )

    # Bill details
    id: int | None = Field(default=None, primary_key=True)
    number: str = Field(max_length=100)
    due_on: date
    supplier: str = Field(max_length=255)
    issued_on: date
    contact_id: int = Field(foreign_key="contact.id")
    amount_cents: int = Field(sa_type=BigInteger)

    # Contact snapshot
    email: str | None = Field(default=None, max_length=254)
    tax_id: str | None = Field(default=None, max_length=100)
    billing_address: str | None = Field(default=None, max_length=2000)
