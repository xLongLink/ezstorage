from longlink import Audit
from sqlmodel import Field
from sqlalchemy import BigInteger


class Account(Audit, table=True):
    """A bank or cash account in the company's bookkeeping currency."""

    # Account details
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=100, unique=True)
    opening_cents: int = Field(default=0, sa_type=BigInteger)
