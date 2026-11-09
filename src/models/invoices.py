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
    amount_cents: int = Field(sa_type=BigInteger)
