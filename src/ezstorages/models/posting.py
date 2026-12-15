from uuid import UUID
from decimal import Decimal
from sqlmodel import Field, SQLModel
from sqlalchemy import Column, BigInteger, CheckConstraint
from ezstorages.types import MAX_UNITS


class Posting(SQLModel, table=True):
    """Store an ordered account movement in signed minor units."""

    __tablename__ = "accounting_postings"
    __table_args__ = (
        CheckConstraint("position >= 0"),
        CheckConstraint("length(account) BETWEEN 1 AND 255 AND account = trim(account)"),
        CheckConstraint(
            f"units != 0 AND units = CAST(units AS BIGINT) AND units BETWEEN -{MAX_UNITS} AND {MAX_UNITS}",
        ),
    )

    entry_id: UUID = Field(foreign_key="accounting_entries.id", primary_key=True)
    position: int = Field(primary_key=True)
    account: str = Field(index=True)
    amount: int = Field(sa_column=Column("units", BigInteger, nullable=False))

    def __str__(self) -> str:
        """Summarize the posting.

        Returns:
            The account code and signed amount in major units.

        """
        amount = Decimal(f"{self.amount}e-2")
        return f"Posting(account={self.account!r}, amount={amount})"
