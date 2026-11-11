from datetime import date
from longlink import Audit
from sqlmodel import Field
from sqlalchemy import BigInteger, CheckConstraint


class Invoice(Audit, table=True):
    """A registered customer invoice, independent of cash received."""

    __table_args__ = (
        CheckConstraint("amount_cents > 0"),
        CheckConstraint("due_on >= issued_on"),
    )

    # Invoice details
    id: int | None = Field(default=None, primary_key=True)
    number: str = Field(max_length=100, unique=True)
    due_on: date
    customer: str = Field(max_length=255)
    issued_on: date
    contact_id: int = Field(foreign_key="contact.id")
    amount_cents: int = Field(sa_type=BigInteger)

    # Customer snapshot
    email: str | None = Field(default=None, max_length=254)
    tax_id: str | None = Field(default=None, max_length=100)
    billing_address: str | None = Field(default=None, max_length=2000)
